"""Customers for sales people: the list, and one customer's 360 view from ERPNext.

ERPNext holds the data; this module only reads it. Sales figures, dues and how fast the customer pays
come from Sales Invoices and the Payment Ledger, which sales roles can't open in ERPNext: they are
read here for a customer the caller may read (the user's choice, as with stock), and only totals and
invoice numbers, dates and amounts leave this module.
"""

import frappe
from frappe.query_builder import Case
from frappe.query_builder.functions import Sum
from frappe.utils import flt, get_first_day, nowdate

PAGE = 20
VIEWS = ("billed", "overdue")


def search(text: str | None, start: int = 0, view: str = "all") -> dict:
	"""One page of customers the caller may read, each with this month's sales and overdue amount.

	view: "all", "billed" (invoiced this month) or "overdue" (an invoice past its due date).
	"""
	filters = {"disabled": 0}
	if view in VIEWS:
		filters["name"] = ["in", _customers_in(view) or [""]]
	or_filters = None
	if text and text.strip():
		pattern = f"%{text.strip()}%"
		or_filters = {f: ["like", pattern] for f in ("name", "customer_name", "mobile_no", *gstin_fields())}
	rows = frappe.get_list(
		"Customer",
		filters=filters,
		or_filters=or_filters,
		fields=[
			"name",
			"customer_name",
			"customer_group",
			"territory",
			"mobile_no",
			"image",
			*gstin_fields(),
		],
		order_by="customer_name asc",
		start=start,
		limit_page_length=PAGE + 1,
	)
	more = len(rows) > PAGE
	rows = rows[:PAGE]
	figures = _figures([row.name for row in rows])
	for row in rows:
		row.update(figures.get(row.name, {"sales_this_month": 0, "overdue": 0}))
	total = frappe.get_list(
		"Customer", filters=filters, or_filters=or_filters, fields=["count(name) as total"]
	)
	return {"rows": rows, "more": more, "total": total[0].total if total else 0}


def _customers_in(view: str) -> list[str]:
	"""Customers with a submitted invoice this month ("billed") or one past its due date ("overdue")."""
	invoice = frappe.qb.DocType("Sales Invoice")
	query = frappe.qb.from_(invoice).select(invoice.customer).distinct().where(invoice.docstatus == 1)
	if view == "billed":
		query = query.where(invoice.posting_date >= _month_start())
	else:
		query = query.where((invoice.outstanding_amount > 0) & (invoice.due_date < nowdate()))
	return [row[0] for row in query.run()]


def _figures(names: list[str]) -> dict[str, dict]:
	"""This month's sales and the overdue amount for each customer on the page, in one query."""
	if not names:
		return {}
	invoice = frappe.qb.DocType("Sales Invoice")
	this_month = Case().when(invoice.posting_date >= _month_start(), invoice.base_grand_total).else_(0)
	overdue = (
		Case()
		.when((invoice.outstanding_amount > 0) & (invoice.due_date < nowdate()), invoice.outstanding_amount)
		.else_(0)
	)
	rows = (
		frappe.qb.from_(invoice)
		.select(invoice.customer, Sum(this_month).as_("sales_this_month"), Sum(overdue).as_("overdue"))
		.where((invoice.docstatus == 1) & invoice.customer.isin(names))
		.groupby(invoice.customer)
	).run(as_dict=True)
	return {
		row.customer: {"sales_this_month": flt(row.sales_this_month), "overdue": flt(row.overdue)}
		for row in rows
	}


def _month_start():
	return get_first_day(nowdate())


def _city(address: str | None) -> str | None:
	return frappe.db.get_value("Address", address, "city") if address else None


def gstin_fields() -> list[str]:
	"""The GSTIN field, which India Compliance adds to Customer; none on sites without it."""
	return ["gstin"] if frappe.get_meta("Customer").has_field("gstin") else []
