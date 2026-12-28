"""Customers for sales people: the list, and one customer's 360 view from ERPNext.

ERPNext holds the data; this module only reads it. Sales figures, dues and how fast the customer pays
come from Sales Invoices and the Payment Ledger, which sales roles can't open in ERPNext: they are
read here for a customer the caller may read (the user's choice, as with stock), and only totals and
invoice numbers, dates and amounts leave this module.
"""

import frappe
from frappe.query_builder import Case
from frappe.query_builder.functions import Max, Sum
from frappe.utils import add_days, date_diff, flt, get_first_day, getdate, nowdate

from sales_one import notes

PAGE = 20
LIST_LIMIT = 10
PAY_DAYS_WINDOW = 365
VIEWS = ("billed", "overdue")
OPEN_ORDER = ("To Deliver and Bill", "To Deliver", "To Bill", "On Hold")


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


def customer(name: str) -> dict:
	doc = frappe.get_doc("Customer", name)
	doc.check_permission("read")
	return {
		"name": doc.name,
		"customer_name": doc.customer_name,
		"customer_group": doc.customer_group,
		"territory": doc.territory,
		"gstin": doc.get("gstin"),
		"mobile_no": doc.mobile_no,
		"email_id": doc.email_id,
		"image": doc.image,
		"city": _city(doc.customer_primary_address),
		"currency": doc.default_currency or frappe.db.get_default("currency") or "INR",
		**_money(doc.name),
		"overdue": _overdue(doc.name),
		"orders": _orders(doc.name),
		"quotes": _quotes(doc.name),
		"people": _people(doc.name),
		"notes": notes.of_customer(doc.name),
	}


def _money(customer: str) -> dict:
	invoice = frappe.qb.DocType("Sales Invoice")
	year_start = _year_start()
	row = (
		frappe.qb.from_(invoice)
		.select(Sum(invoice.base_grand_total))
		.where((invoice.customer == customer) & (invoice.docstatus == 1))
		.where(invoice.posting_date >= year_start)
	).run()
	sales = row[0][0] if row else 0
	outstanding = (
		frappe.qb.from_(invoice)
		.select(Sum(invoice.outstanding_amount))
		.where((invoice.customer == customer) & (invoice.docstatus == 1))
	).run()
	return {
		"sales_this_year": flt(sales),
		"year_start": str(year_start),
		"outstanding": flt(outstanding[0][0] if outstanding else 0),
		"pays_in_days": _pays_in_days(customer),
	}


def _pays_in_days(customer: str) -> int | None:
	"""Average days from invoice to its last payment, for invoices paid in full in the last year."""
	invoice = frappe.qb.DocType("Sales Invoice")
	ledger = frappe.qb.DocType("Payment Ledger Entry")
	rows = (
		frappe.qb.from_(ledger)
		.join(invoice)
		.on(invoice.name == ledger.against_voucher_no)
		.select(invoice.posting_date, Max(ledger.posting_date))
		.where(
			(ledger.party_type == "Customer")
			& (ledger.party == customer)
			& (ledger.against_voucher_type == "Sales Invoice")
			& (ledger.voucher_type != "Sales Invoice")
			& (ledger.delinked == 0)
			& (invoice.docstatus == 1)
			& (invoice.outstanding_amount == 0)
			& (invoice.posting_date >= add_days(nowdate(), -PAY_DAYS_WINDOW))
		)
		.groupby(invoice.name, invoice.posting_date)
	).run()
	days = [max(date_diff(paid, issued), 0) for issued, paid in rows if paid]
	return round(sum(days) / len(days)) if days else None


def _overdue(customer: str) -> dict:
	invoice = frappe.qb.DocType("Sales Invoice")
	where = (
		(invoice.customer == customer)
		& (invoice.docstatus == 1)
		& (invoice.outstanding_amount > 0)
		& (invoice.due_date < nowdate())
	)
	rows = (
		frappe.qb.from_(invoice)
		.select(invoice.name, invoice.due_date, invoice.outstanding_amount, invoice.currency)
		.where(where)
		.orderby(invoice.due_date)
		.limit(LIST_LIMIT)
	).run(as_dict=True)
	total = frappe.qb.from_(invoice).select(Sum(invoice.outstanding_amount)).where(where).run()
	count = len(frappe.qb.from_(invoice).select(invoice.name).where(where).run())
	today = getdate(nowdate())
	for row in rows:
		row.days_late = (today - getdate(row.due_date)).days
	return {"rows": rows, "count": count, "total": flt(total[0][0] if total else 0)}


def _orders(customer: str) -> list[dict]:
	if not frappe.has_permission("Sales Order", "read"):
		return []
	return frappe.get_list(
		"Sales Order",
		filters={"customer": customer, "docstatus": 1, "status": ["in", OPEN_ORDER]},
		fields=[
			"name",
			"transaction_date",
			"delivery_date",
			"grand_total",
			"currency",
			"per_delivered",
			"status",
		],
		order_by="transaction_date desc",
		limit_page_length=LIST_LIMIT,
	)


def _quotes(customer: str) -> list[dict]:
	if not frappe.has_permission("Quotation", "read"):
		return []
	return frappe.get_list(
		"Quotation",
		filters={"quotation_to": "Customer", "party_name": customer, "docstatus": ["<", 2]},
		fields=["name", "status", "grand_total", "currency", "transaction_date", "valid_till", "docstatus"],
		order_by="transaction_date desc",
		limit_page_length=LIST_LIMIT,
	)


def _people(customer: str) -> list[dict]:
	if not frappe.has_permission("Contact", "read"):
		return []
	return frappe.get_list(
		"Contact",
		filters=[
			["Dynamic Link", "link_doctype", "=", "Customer"],
			["Dynamic Link", "link_name", "=", customer],
		],
		fields=["name", "full_name", "designation", "mobile_no", "phone", "email_id"],
		limit_page_length=LIST_LIMIT,
	)


def _city(address: str | None) -> str | None:
	return frappe.db.get_value("Address", address, "city") if address else None


def _year_start():
	from erpnext.accounts.utils import FiscalYearError, get_fiscal_year

	try:
		return getdate(get_fiscal_year(nowdate())[1])
	except FiscalYearError:
		# no fiscal year set up: the Indian one, from 1 April
		today = getdate(nowdate())
		return today.replace(year=today.year if today.month >= 4 else today.year - 1, month=4, day=1)


def documents(user: str, kind: str, manager: bool) -> list[dict]:
	"""The user's latest quotations or open sales orders (a manager's: everyone's they may read)."""
	mine = {} if manager else {"owner": user}
	if kind == "quotes":
		return frappe.get_list(
			"Quotation",
			filters={"docstatus": ["<", 2], **mine},
			fields=[
				"name",
				"quotation_to",
				"party_name",
				"customer_name",
				"status",
				"grand_total",
				"currency",
				"transaction_date",
				"valid_till",
				"docstatus",
			],
			order_by="transaction_date desc, creation desc",
			limit_page_length=PAGE * 2,
		)
	return frappe.get_list(
		"Sales Order",
		filters={"docstatus": 1, "status": ["in", OPEN_ORDER], **mine},
		fields=[
			"name",
			"customer",
			"customer_name",
			"status",
			"grand_total",
			"currency",
			"transaction_date",
			"delivery_date",
			"per_delivered",
			"docstatus",
		],
		order_by="transaction_date desc, creation desc",
		limit_page_length=PAGE * 2,
	)


def gstin_fields() -> list[str]:
	"""The GSTIN field, which India Compliance adds to Customer; none on sites without it."""
	return ["gstin"] if frappe.get_meta("Customer").has_field("gstin") else []
