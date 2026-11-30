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
	"""{user: on duty / ended, since, current status} from today's check-ins and status changes."""
	if not users:
		return {}
	today = getdate(nowdate())
	check_in = frappe.qb.DocType("Sales Check In")
	logs = (
		frappe.qb.from_(check_in)
		.select(check_in.user, check_in.log_type, check_in.time, check_in.work_mode)
		.where(check_in.user.isin(users) & (check_in.time >= today))
		.orderby(check_in.time)
	).run(as_dict=True)
	change = frappe.qb.DocType("Sales Status Change")
	changes = (
		frappe.qb.from_(change)
		.select(change.user, change.status, change.time)
		.where(change.user.isin(users) & (change.time >= today))
		.orderby(change.time)
	).run(as_dict=True)
	state = {}
	for log in logs:
		if log.log_type == "In":
			state[log.user] = {"state": "on_duty", "since": str(log.time), "work_mode": log.work_mode}
		else:
			state[log.user] = {"state": "ended", "ended_at": str(log.time)}
	for row in changes:
		if state.get(row.user, {}).get("state") == "on_duty":
			state[row.user]["work_mode"] = row.status
	return state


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
