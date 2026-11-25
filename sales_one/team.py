"""The Team screen for managers: each sales person's status today and their numbers for a period.

Managers only (checked in the API). A handful of queries for the whole team, none per person.
"""

import frappe
from frappe import _
from frappe.query_builder.functions import Coalesce, Count, Sum
from frappe.utils import get_first_day, get_quarter_start, getdate, nowdate

from sales_one import access
from sales_one.pipeline import OPEN_TASK

PERIODS = ("today", "month", "quarter")


def overview(period: str = "month") -> dict:
	start = _period_start(period)
	users = _sales_people()
	names = [u.name for u in users]
	status = _status_today(names)
	overdue = _count_by("CRM Task", "assigned_to", names, _overdue_filter)
	quotes = _count_by("Quotation", "owner", names, lambda t: (t.creation >= start) & (t.docstatus < 2))
	won = _won(names, start)
	rows = []
	for user in users:
		rows.append(
			{
				"user": user.name,
				"full_name": user.full_name,
				"user_image": user.user_image,
				**status.get(user.name, {"state": "not_started"}),
				"overdue": overdue.get(user.name, 0),
				"quotes": quotes.get(user.name, 0),
				"won_count": won.get(user.name, (0, 0))[0],
				"won_value": won.get(user.name, (0, 0))[1],
			}
		)
	return {"period": period, "start": str(start), "rows": rows}


def _period_start(period: str):
	today = getdate(nowdate())
	if period == "today":
		return today
	if period == "quarter":
		return getdate(get_quarter_start(today))
	return getdate(get_first_day(today))


def _sales_people() -> list:
	"""Enabled users with the Sales One User role (managers themselves are not listed)."""
	role = frappe.qb.DocType("Has Role")
	user = frappe.qb.DocType("User")
	return (
		frappe.qb.from_(user)
		.join(role)
		.on((role.parent == user.name) & (role.parenttype == "User"))
		.select(user.name, user.full_name, user.user_image)
		.where((role.role == "Sales One User") & (user.enabled == 1))
		.distinct()
		.orderby(user.full_name)
	).run(as_dict=True)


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


def _won(users: list[str], start) -> dict:
	if not users:
		return {}
	won = frappe.get_all("CRM Deal Status", filters={"type": "Won"}, pluck="name") or [""]
	deal = frappe.qb.DocType("CRM Deal")
	rows = (
		frappe.qb.from_(deal)
		.select(deal.deal_owner, Count(deal.name), Sum(deal.deal_value))
		.where(
			deal.deal_owner.isin(users)
			& deal.status.isin(won)
			& (Coalesce(deal.closed_date, deal.modified) >= start)
		)
		.groupby(deal.deal_owner)
	).run()
	return {owner: (count, value or 0) for owner, count, value in rows}


def require_manager():
	if not access.is_manager():
		frappe.throw(_("Only a Sales One Manager can see the team."), frappe.PermissionError)
