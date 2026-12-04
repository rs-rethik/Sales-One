"""The Team screen: each sales person's status today and their numbers for a period.

Who is on it follows sales_one/scope.py, the same rule as the Pipeline:
- Sales One Manager (and System Manager): every Sales One User and Regional Manager.
- Sales One Regional Manager: themselves and the Sales Persons below them in the Sales Person tree.
- Sales One User: only themselves, never their teammates.

A handful of queries for the whole team, none per person.
"""

import frappe
from frappe.query_builder.functions import Coalesce, Count, Sum
from frappe.utils import get_first_day, get_quarter_start, getdate, nowdate

from sales_one import scope
from sales_one.pipeline import OPEN_TASK, OPEN_TYPES

PERIODS = ("today", "month", "quarter")
TEAM_ROLES = ("Sales One User", "Sales One Regional Manager")


def overview(user: str, period: str = "month") -> dict:
	start = _period_start(period)
	people = _people(members(user))
	names = [p.name for p in people]
	status = _status_today(names)
	overdue = _count_by("CRM Task", "assigned_to", names, _overdue_filter)
	done = _count_by("CRM Task", "assigned_to", names, lambda t: (t.status == "Done") & (t.modified >= start))
	quotes = _count_by("Quotation", "owner", names, lambda t: (t.creation >= start) & (t.docstatus < 2))
	won = _deals_by_owner(names, ("Won",), start)
	lost = _deals_by_owner(names, ("Lost",), start)
	open_deals = _deals_by_owner(names, OPEN_TYPES)
	rows = []
	for person in people:
		won_count, won_value = won.get(person.name, (0, 0))
		lost_count = lost.get(person.name, (0, 0))[0]
		open_count, open_value = open_deals.get(person.name, (0, 0))
		closed = won_count + lost_count
		rows.append(
			{
				"user": person.name,
				"full_name": person.full_name,
				"user_image": person.user_image,
				"designation": person.designation,
				"is_me": person.name == user,
				**status.get(person.name, {"state": "not_started"}),
				"overdue": overdue.get(person.name, 0),
				"tasks_done": done.get(person.name, 0),
				"quotes": quotes.get(person.name, 0),
				"won_count": won_count,
				"won_value": won_value,
				"lost_count": lost_count,
				"win_rate": round(100 * won_count / closed) if closed else None,
				"open_count": open_count,
				"open_value": open_value,
			}
		)
	rows.sort(key=lambda r: (-r["won_value"], -r["won_count"], r["full_name"] or ""))
	return {
		"period": period,
		"start": str(start),
		"reach": reach(user),
		"rows": rows,
		"totals": {
			"won_value": sum(r["won_value"] for r in rows),
			"won_count": sum(r["won_count"] for r in rows),
			"open_value": sum(r["open_value"] for r in rows),
			"open_count": sum(r["open_count"] for r in rows),
			"on_duty": sum(1 for r in rows if r["state"] == "on_duty"),
			"ended": sum(1 for r in rows if r["state"] == "ended"),
			"not_started": sum(1 for r in rows if r["state"] == "not_started"),
		},
	}


def members(user: str) -> list[str]:
	"""The users whose numbers this user may see."""
	reach = scope.get(user)
	if reach.everything:
		return frappe.get_all(
			"Has Role",
			filters={"parenttype": "User", "role": ["in", TEAM_ROLES]},
			pluck="parent",
			distinct=True,
		)
	if reach.regional:
		return list(reach.users)
	return [user]


def reach(user: str) -> str:
	"""What the screen shows: ``all`` (a manager), ``team`` (a regional manager) or ``me``."""
	reach = scope.get(user)
	return "all" if reach.everything else "team" if reach.regional else "me"


def _people(users: list[str]) -> list:
	"""Enabled users among ``users``, with their name, picture and Employee designation."""
	if not users:
		return []
	user = frappe.qb.DocType("User")
	employee = frappe.qb.DocType("Employee")
	rows = (
		frappe.qb.from_(user)
		.left_join(employee)
		.on(employee.user_id == user.name)
		.select(user.name, user.full_name, user.user_image, employee.designation)
		.where(user.name.isin(users) & (user.enabled == 1))
		.orderby(user.full_name)
	).run(as_dict=True)
	# a user linked to two Employee records is listed once
	people = {}
	for row in rows:
		people.setdefault(row.name, row)
	return list(people.values())


def _period_start(period: str):
	today = getdate(nowdate())
	if period == "today":
		return today
	if period == "quarter":
		return getdate(get_quarter_start(today))
	return getdate(get_first_day(today))


def _status_today(users: list[str]) -> dict:
	"""{user: on duty / ended, since, current status, where they checked in and out} from today's
	check-ins and status changes. ``first_in``: the day's first check-in (a day started again after
	an End day by mistake keeps it); ``check_in`` / ``check_out``: the latest one's place."""
	if not users:
		return {}
	today = getdate(nowdate())
	logs = _check_ins_today(users)
	change = frappe.qb.DocType("Sales Status Change")
	changes = (
		frappe.qb.from_(change)
		.select(change.user, change.status, change.time)
		.where(change.user.isin(users) & (change.time >= today))
		.orderby(change.time)
	).run(as_dict=True)
	state = {}
	first_in = {}
	for log in logs:
		if log.log_type == "In":
			first_in.setdefault(log.user, str(log.time))
			state[log.user] = {
				"state": "on_duty",
				"since": str(log.time),
				"work_mode": log.work_mode,
				"check_in": _place(log),
			}
		else:
			state[log.user] = {
				**state.get(log.user, {}),
				"state": "ended",
				"ended_at": str(log.time),
				"check_out": _place(log),
			}
	for user, time in first_in.items():
		state[user]["first_in"] = time
	for row in changes:
		if state.get(row.user, {}).get("state") == "on_duty":
			state[row.user]["work_mode"] = row.status
	return state


def day(user: str, person: str) -> dict:
	"""``person``'s day so far, for ``user`` who may see them (members): check-ins and check-outs with
	where they were, and the status changes between them, oldest first."""
	if person not in members(user):
		frappe.throw(frappe._("{0} isn't in your team.").format(person), frappe.PermissionError)
	today = getdate(nowdate())
	events = [
		{
			"kind": "in" if log.log_type == "In" else "out",
			"time": str(log.time),
			"work_mode": log.work_mode,
			"note": log.note,
			"place": _place(log),
		}
		for log in _check_ins_today([person])
	]
	change = frappe.qb.DocType("Sales Status Change")
	events += [
		{"kind": "status", "time": str(row.time), "work_mode": row.status}
		for row in (
			frappe.qb.from_(change)
			.select(change.status, change.time)
			.where((change.user == person) & (change.time >= today))
		).run(as_dict=True)
	]
	events.sort(key=lambda event: event["time"])
	return {
		"user": person,
		"full_name": frappe.utils.get_fullname(person),
		"date": str(today),
		"events": events,
	}


def _check_ins_today(users: list[str]) -> list:
	check_in = frappe.qb.DocType("Sales Check In")
	return (
		frappe.qb.from_(check_in)
		.select(
			check_in.user,
			check_in.log_type,
			check_in.time,
			check_in.work_mode,
			check_in.note,
			check_in.latitude,
			check_in.longitude,
			check_in.accuracy,
		)
		.where(check_in.user.isin(users) & (check_in.time >= getdate(nowdate())))
		.orderby(check_in.time)
	).run(as_dict=True)


def _place(log) -> dict | None:
	"""Where a check-in or check-out was made: its GPS point and how sure the phone was (metres)."""
	if log.latitude is None or log.longitude is None:
		return None
	return {"latitude": log.latitude, "longitude": log.longitude, "accuracy": log.accuracy}


def _overdue_filter(task):
	return task.status.isin(OPEN_TASK) & (task.due_date < getdate(nowdate()))


def _count_by(doctype: str, field: str, users: list[str], condition) -> dict:
	if not users:
		return {}
	table = frappe.qb.DocType(doctype)
	return dict(
		frappe.qb.from_(table)
		.select(table[field], Count(table.name))
		.where(table[field].isin(users) & condition(table))
		.groupby(table[field])
		.run()
	)


def _deals_by_owner(users: list[str], types: tuple, start=None) -> dict:
	"""{owner: (count, value)} of their deals in a status of these types; closed since ``start``."""
	if not users:
		return {}
	statuses = frappe.get_all("CRM Deal Status", filters={"type": ["in", types]}, pluck="name") or [""]
	deal = frappe.qb.DocType("CRM Deal")
	found = (
		frappe.qb.from_(deal)
		.select(deal.deal_owner, Count(deal.name), Sum(deal.deal_value))
		.where(deal.deal_owner.isin(users) & deal.status.isin(statuses))
		.groupby(deal.deal_owner)
	)
	if start:
		found = found.where(Coalesce(deal.closed_date, deal.modified) >= start)
	return {owner: (count, value or 0) for owner, count, value in found.run()}
