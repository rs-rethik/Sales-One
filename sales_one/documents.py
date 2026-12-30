"""One ERPNext Quotation or Sales Order for Sales One's document page: its lines, its totals and the
records it links to (customer, deal, the quotation an order came from and its invoices, the orders made from
a quotation)."""

import frappe
from frappe import _
from frappe.utils import cint, flt, getdate, nowdate

from sales_one import order_details, order_invoices, order_progress, scope, stock

QUOTATION = "Quotation"
SALES_ORDER = "Sales Order"
DEAL = "CRM Deal"
# CRM's ERPNext integration adds crm_deal to Quotation; Pranera's sites have custom_crm_deal on Sales Order
DEAL_FIELDS = {QUOTATION: "crm_deal", SALES_ORDER: "custom_crm_deal"}
LINKED_FIELDS = ["name", "status", "docstatus", "grand_total", "currency", "transaction_date"]


def deal_field(doctype: str) -> str | None:
	"""The field that links a quotation or order to its CRM Deal, when the site has it."""
	field = DEAL_FIELDS[doctype]
	return field if frappe.get_meta(doctype).has_field(field) else None


def document(doctype: str, name: str) -> dict:
	if doctype not in DEAL_FIELDS:
		frappe.throw(_("Only a quotation or a sales order opens here, not a {0}.").format(doctype))
	doc = frappe.get_doc(doctype, name)
	doc.check_permission("read")
	is_quotation = doctype == QUOTATION
	from sales_one import order_edit, order_flow

	return {
		"doctype": doctype,
		"name": doc.name,
		"status": doc.status,
		"docstatus": doc.docstatus,
		"transaction_date": doc.transaction_date,
		"valid_till": doc.get("valid_till"),
		"delivery_date": doc.get("delivery_date"),
		"customer_name": doc.customer_name,
		"currency": doc.currency,
		"net_total": doc.net_total,
		"taxes": doc.total_taxes_and_charges,
		"grand_total": doc.grand_total,
		"progress": None if is_quotation else order_progress.of_order(doc),
		"tax_lines": _tax_lines(doc),
		# why the user can't edit the order; empty when they can
		"locked": None if is_quotation else order_edit.locked(doc),
		"flow": None if is_quotation else order_flow.of(doc),
		"details": None if is_quotation else order_details.of(doc),
		"desk_url": doc.get_url(),
		"lines": _lines(doc.items, is_quotation),
		"links": _links(doc),
		"print": printing(doc),
	}


def printing(doc) -> dict:
	"""The print formats the document can be printed in, its usual one first, and why it can't be
	printed, by the same rules as ERPNext's own Print page."""
	settings = frappe.get_cached_doc("Print Settings")
	blocked = ""
	if not doc.has_permission("print"):
		blocked = _("You don't have permission to print this.")
	elif doc.docstatus.is_draft() and not cint(settings.allow_print_for_draft):
		blocked = _("A draft can't be printed. Submit it first.")
	elif doc.docstatus.is_cancelled() and not cint(settings.allow_print_for_cancelled):
		blocked = _("A cancelled document can't be printed.")
	# names only: a salesperson need not be able to open the Print Format records
	names = frappe.get_all(
		"Print Format",
		filters={"doc_type": doc.doctype, "disabled": 0, "raw_printing": 0},
		pluck="name",
		order_by="name asc",
	)
	usual = doc.meta.default_print_format
	first = usual if usual in names else "Standard"
	return {
		"formats": [first, *(name for name in names if name != first)],
		"letterhead": bool(cint(settings.with_letterhead)),
		"blocked": blocked,
	}


def _lines(rows, is_quotation: bool) -> list[dict]:
	texts = stock.texts_of([row.item_code for row in rows])
	return [_line(row, is_quotation, texts.get(row.item_code) or {}) for row in rows]


def _line(row, is_quotation: bool, item: dict) -> dict:
	line = {
		"name": row.name,
		"item_code": row.item_code,
		"item_name": row.item_name,
		"commercial_name": item.get("commercial_name"),
		"description": item.get("description"),
		"qty": row.qty,
		"uom": row.uom,
		"rate": row.rate,
		"amount": row.amount,
	}
	if is_quotation:
		# what is left to order, in the line's own unit (ERPNext keeps ordered_qty in stock units)
		left = flt(row.stock_qty) - flt(row.ordered_qty)
		line["left_to_order"] = max(left, 0) / (flt(row.conversion_factor) or 1)
	else:
		line.update(order_details.line(row))
	return line


def _tax_lines(doc) -> list[dict]:
	"""Each tax with an amount, without the company's short name after it."""
	suffix = " - " + (frappe.get_cached_value("Company", doc.company, "abbr") or "") if doc.company else ""
	return [
		{
			"label": (tax.description or tax.account_head or "").removesuffix(suffix),
			"amount": flt(tax.tax_amount_after_discount_amount),
		}
		for tax in doc.taxes
		if flt(tax.tax_amount_after_discount_amount)
	]


def _links(doc) -> list[dict]:
	links = []
	customer = (
		doc.party_name if doc.doctype == QUOTATION and doc.quotation_to == "Customer" else doc.get("customer")
	)
	if customer and frappe.has_permission("Customer", "read", doc=customer):
		links.append({"doctype": "Customer", "name": customer, "title": doc.customer_name})
	field = deal_field(doc.doctype)
	deal = doc.get(field) if field else None
	if deal and scope.can(DEAL, deal):
		title = frappe.db.get_value(DEAL, deal, "organization")
		links.append({"doctype": DEAL, "name": deal, "title": title or deal})
	if doc.doctype == QUOTATION:
		links += _orders_from(doc.name)
	else:
		links += _quotations_of(doc)
		links += order_invoices.of(doc.name)
	return links


def _orders_from(quotation: str) -> list[dict]:
	if not frappe.has_permission(SALES_ORDER, "read"):
		return []
	rows = frappe.get_list(
		SALES_ORDER,
		filters=[["Sales Order Item", "prevdoc_docname", "=", quotation], ["docstatus", "<", 2]],
		fields=LINKED_FIELDS,
		# the child-table filter joins Sales Order Item, which has a creation column too
		order_by="`tabSales Order`.creation desc",
		distinct=True,
		limit_page_length=20,
	)
	return [{**row, "doctype": SALES_ORDER, "title": row.name} for row in rows]


def _quotations_of(order) -> list[dict]:
	names = sorted({row.prevdoc_docname for row in order.items if row.prevdoc_docname})
	if not names or not frappe.has_permission(QUOTATION, "read"):
		return []
	rows = frappe.get_list(
		QUOTATION, filters={"name": ["in", names]}, fields=LINKED_FIELDS, limit_page_length=len(names)
	)
	return [{**row, "doctype": QUOTATION, "title": row.name} for row in rows]
