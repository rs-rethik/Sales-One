"""The Today screen: what waits for the signed-in sales person today.

Frappe CRM and ERPNext hold the data; this module only reads it:
- tasks: their open CRM tasks due today, and the overdue ones (follow-ups);
- figures: open leads, overdue follow-ups and tasks due today, for a manager those of the whole team;
- leads and deals that wait for them (sales_one/attention.py);
- selling fast: the company's most-ordered items of the last TOP_ITEM_DAYS days, with their stock.
"""

import frappe
from frappe.query_builder import Order
from frappe.query_builder.functions import Sum
from frappe.utils import add_days, add_to_date, get_datetime, nowdate

from sales_one import attention, pipeline, stock, team
from sales_one.activity import LEAD

LIMIT = 8
OPEN_TASK = ("Backlog", "Todo", "In Progress")
TOP_ITEMS = 8
TOP_ITEM_DAYS = 7


def get(user: str) -> dict:
	return {
		**tasks(user),
		**attention.for_user(user),
		"top_items": {"rows": top_items(), "days": TOP_ITEM_DAYS},
		"currency": _currency(),
	}


def tasks(user: str) -> dict:
	"""The user's open CRM tasks due today, and those already past due, with the figures above them: a
	task that is done or moved changes both."""
	start = get_datetime(nowdate())
	due_today, past_due = _due_filters(start)
	mine = {"assigned_to": user}
	sections = {
		"tasks_today": _task_section({**due_today, **mine}, start),
		"overdue": _task_section({**past_due, **mine}, start),
	}
	return {**sections, "figures": _figures(user, sections)}


def due_count(user: str) -> int:
	"""The user's open tasks due today or already overdue: the Tasks badge of the laptop's top bar."""
	due_today, past_due = _due_filters(get_datetime(nowdate()))
	return _count_tasks(due_today, [user]) + _count_tasks(past_due, [user])


def _due_filters(start_of_today) -> tuple[dict, dict]:
	"""The filters for open tasks due today, and for the overdue ones."""
	still_open = {"status": ["in", OPEN_TASK]}
	return (
		{**still_open, "due_date": ["between", [start_of_today, add_days(start_of_today, 1)]]},
		{**still_open, "due_date": before(start_of_today)},
	)


def before(start_of_today) -> list:
	"""Due before today. Not "<", which Frappe also answers with the tasks that have no date."""
	return ["between", [get_datetime("1900-01-01"), add_to_date(start_of_today, seconds=-1)]]


def _figures(user: str, sections: dict) -> dict:
	"""The three numbers on Home. ``reach`` says whose they are, as on Team: the user's own (``me``), or
	for a regional manager (``team``) and a manager (``all``) everyone's they see, their own included."""
	reach = team.reach(user)
	if reach == "me":
		follow_ups, due = sections["overdue"]["total"], sections["tasks_today"]["total"]
	else:
		people = frappe.get_all(
			"User", filters={"name": ["in", [user, *team.members(user)]], "enabled": 1}, pluck="name"
		)
		due_today, past_due = _due_filters(get_datetime(nowdate()))
		follow_ups, due = _count_tasks(past_due, people), _count_tasks(due_today, people)
	return {
		"reach": reach,
		"leads": pipeline.open_count(LEAD, user, mine=reach == "me"),
		"follow_ups": follow_ups,
		"tasks": due,
	}


def _count_tasks(filters: dict, people: list[str]) -> int:
	"""Counted without the caller's CRM Task permission, which shows them only their own tasks: ``people``
	are the ones whose numbers Team already shows them."""
	return frappe.get_all(
		"CRM Task", filters={**filters, "assigned_to": ["in", people]}, fields=["count(name) as total"]
	)[0].total


def top_items() -> list[dict]:
	"""The most-ordered items, most first, as stock cards when the user may read stock (photo, names,
	stock free to sell). Company-wide by design (the user's choice): it shows what is selling, without
	amounts, so it reads the orders without the caller's Sales Order permission."""
	order = frappe.qb.DocType("Sales Order")
	line = frappe.qb.DocType("Sales Order Item")
	query = (
		frappe.qb.from_(line)
		.join(order)
		.on(order.name == line.parent)
		.select(line.item_code, line.item_name)
		.where((order.docstatus == 1) & (order.transaction_date >= add_days(nowdate(), 1 - TOP_ITEM_DAYS)))
		.groupby(line.item_code, line.item_name)
		.orderby(Sum(line.stock_qty), order=Order.desc)
		.limit(TOP_ITEMS)
	)
	if (starts := stock.prefix_criterion(line.item_code)) is not None:
		query = query.where(starts)
	rows = query.run(as_dict=True)
	if not rows or not (frappe.has_permission("Item", "read") and frappe.has_permission("Bin", "read")):
		return rows
	cards = {card.name: card for card in stock.item_cards([row.item_code for row in rows])}
	for row in rows:
		row.update(cards.get(row.item_code) or {})
	return rows


def record_titles(pairs: list[tuple[str, str]]) -> dict:
	"""{(doctype, name): {title, mobile_no}} for CRM deals and leads, one query per doctype. The mobile
	number is for the Call and WhatsApp buttons on a task."""
	found = {}
	for doctype, spec in attention.SPEC.items():
		names = [name for dt, name in pairs if dt == doctype and name]
		if not names:
			continue
		for row in frappe.get_list(
			doctype,
			filters={"name": ["in", names]},
			fields=["name", "mobile_no", *spec["title"]],
			limit_page_length=0,
		):
			title = next((row.get(f) for f in spec["title"] if row.get(f)), row.name)
			found[(doctype, row.name)] = {"title": title, "mobile_no": row.mobile_no}
	return found


def _task_section(filters: dict, start_of_today) -> dict:
	rows = frappe.get_list(
		"CRM Task",
		filters=filters,
		fields=["name", "title", "status", "priority", "due_date", "reference_doctype", "reference_docname"],
		order_by="due_date asc",
		limit_page_length=LIMIT,
	)
	records = record_titles([(r.reference_doctype, r.reference_docname) for r in rows])
	for row in rows:
		record = records.get((row.reference_doctype, row.reference_docname)) or {}
		row.reference_title = record.get("title")
		row.mobile_no = record.get("mobile_no")
		row.overdue = row.due_date < start_of_today
	total = len(frappe.get_list("CRM Task", filters=filters, pluck="name", limit_page_length=0))
	return {"rows": rows, "total": total}


def _currency() -> str:
	return (
		frappe.db.get_single_value("FCRM Settings", "currency") or frappe.db.get_default("currency") or "INR"
	)
