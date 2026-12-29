"""One ERPNext Quotation or Sales Order for Sales One's document page: its lines, its totals and the
records it links to (customer, deal, the quotation an order came from, the orders made from a quotation)."""

import frappe
from frappe import _
from frappe.utils import cint, flt, getdate, nowdate

from sales_one import scope, stock

QUOTATION = "Quotation"
SALES_ORDER = "Sales Order"
DEAL = "CRM Deal"
# CRM's ERPNext integration adds crm_deal to Quotation; Pranera's sites have custom_crm_deal on Sales Order
DEAL_FIELDS = {QUOTATION: "crm_deal", SALES_ORDER: "custom_crm_deal"}
CLOSED_QUOTATION = ("Lost", "Expired", "Cancelled")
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
	data = {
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
		"per_delivered": doc.get("per_delivered"),
		"per_billed": doc.get("per_billed"),
		"desk_url": doc.get_url(),
		"lines": _lines(doc.items, is_quotation),
		"links": _links(doc),
		"print": printing(doc),
	}
	if is_quotation:
		data["order_block"] = _order_block(doc, data["lines"])
	return data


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
		line["delivered_qty"] = row.delivered_qty
	return line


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


def _order_block(doc, lines: list[dict]) -> str | None:
	"""Why no sales order can be made from this quotation now; None when one can."""
	if not frappe.has_permission(SALES_ORDER, "create"):
		return _("You can't make sales orders. Ask your manager for access.")
	if doc.docstatus != 1:
		return _("Submit the quotation before ordering from it.")
	if doc.status in CLOSED_QUOTATION:
		return _("This quotation is {0}.").format(_(doc.status).lower())
	allow_expired = frappe.db.get_single_value(
		"Selling Settings", "allow_sales_order_creation_for_expired_quotation"
	)
	if doc.valid_till and getdate(doc.valid_till) < getdate(nowdate()) and not allow_expired:
		return _("This quotation was valid till {0}. Make a new one.").format(
			frappe.format(doc.valid_till, "Date")
		)
	if not any(line["left_to_order"] > 0 for line in lines):
		return _("Everything on this quotation is already ordered.")
	return None
