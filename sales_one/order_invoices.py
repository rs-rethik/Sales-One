"""The Sales Invoices of one Sales Order, for the order's page: what went out on each, from which batch and
warehouse, and how it was sent. No rates or amounts: a salesperson opens it to see what was delivered."""

import frappe
from frappe import _
from frappe.utils import flt

from sales_one import stock

SALES_ORDER = "Sales Order"
SALES_INVOICE = "Sales Invoice"
LINE = "Sales Invoice Item"
FIELDS = ["name", "status", "docstatus", "posting_date", "is_return", "is_debit_note", "update_stock"]
# how the goods were sent, where the site has these fields
TRANSPORT = ("transporter_name", "vehicle_no", "lr_no", "lr_date")
MOST = 100


def of(order: str) -> list[dict]:
	"""The order's invoices the user may read, newest first, each with its quantity per unit."""
	if not frappe.has_permission(SALES_INVOICE, "read"):
		return []
	lines = frappe.get_all(
		LINE,
		filters={"sales_order": order, "parenttype": SALES_INVOICE, "docstatus": ["<", 2]},
		fields=["parent", "qty", "uom"],
	)
	if not lines:
		return []
	invoices = frappe.get_list(
		SALES_INVOICE,
		filters={"name": ["in", list({line.parent for line in lines})]},
		fields=FIELDS,
		order_by="posting_date desc, creation desc",
		limit_page_length=MOST,
	)
	return [
		{
			"doctype": SALES_INVOICE,
			"name": invoice.name,
			"title": invoice.name,
			"status": invoice.status,
			"docstatus": invoice.docstatus,
			"posting_date": invoice.posting_date,
			"kind": kind(invoice),
			"quantities": _per_unit([line for line in lines if line.parent == invoice.name]),
		}
		for invoice in invoices
	]


def kind(invoice) -> str:
	"""A debit note, or a credit note that brought no stock back, corrects only the price."""
	if invoice.is_debit_note or (invoice.is_return and not invoice.update_stock):
		return "price"
	return "return" if invoice.is_return else "delivery"


def detail(order: str, name: str) -> dict:
	"""One invoice, only its lines for this order: an invoice can bill several orders."""
	frappe.get_doc(SALES_ORDER, order).check_permission("read")
	invoice = frappe.get_doc(SALES_INVOICE, name)
	invoice.check_permission("read")
	rows = [row for row in invoice.items if row.sales_order == order]
	if not rows:
		frappe.throw(_("{0} has nothing from {1}.").format(name, order))
	return {
		"name": invoice.name,
		"status": invoice.status,
		"docstatus": invoice.docstatus,
		"posting_date": invoice.posting_date,
		"kind": kind(invoice),
		"other_lines": len(invoice.items) - len(rows),
		"items": _items(rows),
		**{field: invoice.get(field) or None for field in TRANSPORT},
	}


def _per_unit(rows) -> list[dict]:
	units = {}
	for row in rows:
		units[row.uom] = units.get(row.uom, 0) + flt(row.qty)
	return [{"uom": uom, "qty": flt(qty, 3)} for uom, qty in units.items()]


def _items(rows) -> list[dict]:
	"""One entry per item and unit, with what came from each batch and warehouse."""
	texts = stock.texts_of([row.item_code for row in rows])
	bundled = _bundled(rows)
	names = _warehouse_names(rows, bundled)
	items = {}
	for row in rows:
		item = items.setdefault(
			(row.item_code, row.uom),
			{
				**(texts.get(row.item_code) or {}),
				"item_code": row.item_code,
				"item_name": row.item_name,
				"uom": row.uom,
				"qty": 0,
				"places": {},
			},
		)
		item["qty"] = flt(item["qty"] + flt(row.qty), 3)
		for batch, warehouse, qty, rolls in _places(row, bundled):
			place = item["places"].setdefault(
				(batch, warehouse),
				{"batch_no": batch, "warehouse": names.get(warehouse) or warehouse, "qty": 0, "rolls": 0},
			)
			place["qty"] = flt(place["qty"] + qty, 3)
			place["rolls"] += rolls
	return [{**item, "places": list(item["places"].values())} for item in items.values()]


def _places(row, bundled: dict) -> list[tuple]:
	"""(batch, warehouse, quantity in the line's unit, rolls) of one invoice line."""
	entries = bundled.get(row.get("serial_and_batch_bundle")) if not row.batch_no else None
	if not entries:
		return [(row.batch_no or None, row.warehouse, flt(row.qty), int(flt(row.get("no_of_rolls"))))]
	# a bundle counts in stock units, negative when the goods go out
	sign, factor = (-1 if flt(row.qty) < 0 else 1), flt(row.conversion_factor) or 1
	return [
		(entry.batch_no, entry.warehouse or row.warehouse, sign * abs(flt(entry.qty)) / factor, 0)
		for entry in entries
	]


def _bundled(rows) -> dict[str, list]:
	"""{bundle: its batches}, for the lines that name no batch themselves."""
	bundles = [
		row.serial_and_batch_bundle for row in rows if row.serial_and_batch_bundle and not row.batch_no
	]
	found = {}
	if bundles:
		# the user may read the invoice, which these rows belong to
		for entry in frappe.get_all(
			"Serial and Batch Entry",
			filters={"parent": ["in", bundles], "batch_no": ["is", "set"]},
			fields=["parent", "batch_no", "warehouse", "qty"],
			order_by="idx asc",
		):
			found.setdefault(entry.parent, []).append(entry)
	return found


def _warehouse_names(rows, bundled: dict) -> dict[str, str]:
	codes = {row.warehouse for row in rows} | {e.warehouse for entries in bundled.values() for e in entries}
	return dict(
		frappe.get_all(
			"Warehouse",
			filters={"name": ["in", [code for code in codes if code] or [""]]},
			fields=["name", "warehouse_name"],
			as_list=True,
		)
	)
