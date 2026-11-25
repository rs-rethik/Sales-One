"""The Today screen: what waits for the signed-in sales person today.

Frappe CRM and ERPNext hold the data; this module only reads it:
- tasks: their open CRM tasks due today, and the overdue ones (follow-ups);
- leads and deals that wait for them (sales_one/attention.py);
- top-selling items: the company's most-ordered items of the last TOP_ITEM_DAYS days.
"""

import frappe
from frappe.query_builder import Order
from frappe.query_builder.functions import Sum
from frappe.utils import add_days, get_datetime, nowdate

from sales_one import attention

LIMIT = 8
OPEN_TASK = ("Backlog", "Todo", "In Progress")
TOP_ITEMS = 5
TOP_ITEM_DAYS = 7


def get(user: str) -> dict:
	return {
		**tasks(user),
		**attention.for_user(user),
		"top_items": {"rows": top_items(), "days": TOP_ITEM_DAYS},
		"currency": _currency(),
	}


def tasks(user: str) -> dict:
	"""The user's open CRM tasks due today, and those already past due."""
	start = get_datetime(nowdate())
	mine = {"assigned_to": user, "status": ["in", OPEN_TASK]}
	return {
		"tasks_today": _task_section({**mine, "due_date": ["between", [start, add_days(start, 1)]]}, start),
		"overdue": _task_section({**mine, "due_date": ["<", start]}, start),
	}


def top_items() -> list[dict]:
	"""Item names only, most ordered first. Company-wide by design (the user's choice): it shows what is
	selling, without amounts, so it reads the orders without the caller's Sales Order permission."""
	order = frappe.qb.DocType("Sales Order")
	line = frappe.qb.DocType("Sales Order Item")
	return (
		frappe.qb.from_(line)
		.join(order)
		.on(order.name == line.parent)
		.select(line.item_code, line.item_name)
		.where((order.docstatus == 1) & (order.transaction_date >= add_days(nowdate(), 1 - TOP_ITEM_DAYS)))
		.groupby(line.item_code, line.item_name)
		.orderby(Sum(line.stock_qty), order=Order.desc)
		.limit(TOP_ITEMS)
	).run(as_dict=True)


def record_titles(pairs: list[tuple[str, str]]) -> dict:
	"""Show names for CRM deals and leads, one query per doctype."""
	titles = {}
	for doctype, spec in attention.SPEC.items():
		names = [name for dt, name in pairs if dt == doctype and name]
		if not names:
			continue
		for row in frappe.get_list(
			doctype, filters={"name": ["in", names]}, fields=["name", *spec["title"]], limit_page_length=0
		):
			titles[(doctype, row.name)] = next((row.get(f) for f in spec["title"] if row.get(f)), row.name)
	return titles


def _task_section(filters: dict, start_of_today) -> dict:
	rows = frappe.get_list(
		"CRM Task",
		filters=filters,
		fields=["name", "title", "status", "priority", "due_date", "reference_doctype", "reference_docname"],
		order_by="due_date asc",
		limit_page_length=LIMIT,
	)
	titles = record_titles([(r.reference_doctype, r.reference_docname) for r in rows])
	for row in rows:
		row.reference_title = titles.get((row.reference_doctype, row.reference_docname))
		row.overdue = row.due_date < start_of_today
	total = len(frappe.get_list("CRM Task", filters=filters, pluck="name", limit_page_length=0))
	return {"rows": rows, "total": total}


def _currency() -> str:
	return (
		frappe.db.get_single_value("FCRM Settings", "currency") or frappe.db.get_default("currency") or "INR"
	)
