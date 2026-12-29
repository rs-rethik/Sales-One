"""The products on a lead or deal after it is made: the salesperson adds, removes or changes them with the
same picker as the lead form (RecordProducts.vue)."""

import frappe
from frappe import _
from frappe.utils import flt

from sales_one import scope
from sales_one.activity import DEAL, LEAD
from sales_one.capture import add_products, item_names
from sales_one.create import checked_products
from sales_one.crm_lines import item_codes


def lines(doctype: str, name: str) -> list[dict]:
	"""The record's ERPNext products as the picker's lines, with the quantity and rate saved."""
	record = scope.doc(_checked(doctype), name)
	pairs = [(row, item) for row, item in _with_items(record) if item]
	looks = _looks([item for _row, item in pairs])
	# an item on two lines comes back as two, so that saving doesn't drop one
	return [{**looks[item.name], "qty": row.qty, "rate": row.rate} for row, item in pairs]


def shown(codes: list[str]) -> dict:
	"""{item: how a form's line shows it}, for the items the user may pick."""
	from sales_one.stock import lines_for

	return _looks(lines_for(codes)) if codes else {}


def _looks(items: list) -> dict:
	from sales_one.stock_board import _swatches

	swatches = _swatches()
	return {
		item.name: {
			"item_code": item.name,
			"item_name": item.item_name or item.name,
			"commercial_name": item.get("commercial_name"),
			"description": item.get("description"),
			"fabric": item.get("commercial_name") or item.item_name or item.name,
			"colour": item.get("color") or "",
			"width": item.get("width") or "",
			"hex": swatches.of(item.get("color")),
			"uom": item.stock_uom,
			"available": item.available,
		}
		for item in items
	}


def save(doctype: str, name: str, rows) -> dict:
	"""Replace the lines the picker showed with its own. A line it can't show stays as it is: one typed in
	CRM's own form, or one whose item is disabled or gone."""
	record = scope.doc(_checked(doctype), name, "write")
	items = checked_products(rows)
	names = item_names(items)
	for index, row in enumerate(items, start=1):
		if row["item_code"] not in names:
			frappe.throw(_("Product {0}: item {1} wasn't found.").format(index, row["item_code"]))
	kept, saved = [], {}
	for row, item in _with_items(record):
		if item:
			saved.setdefault(item.name, []).append(row)
		else:
			kept.append(row)
	added = []
	for item in items:
		# a line already there keeps what else CRM's form put on it
		rows = saved.get(item["item_code"])
		if rows:
			kept.append(_changed(rows.pop(0), item))
		else:
			added.append(item)
	record.products = kept
	add_products(record, added, names)
	for index, row in enumerate(record.products, start=1):
		row.idx = index
	scope.save(record)
	return {"count": len(record.products)}


def _checked(doctype: str) -> str:
	if doctype not in (DEAL, LEAD):
		frappe.throw(_("Products are changed only on a deal or a lead, not {0}.").format(doctype))
	return doctype


def _changed(row, item: dict):
	if flt(row.qty) != item["qty"] or flt(row.rate) != item["rate"]:
		row.qty, row.rate = item["qty"], item["rate"]
		row.amount = row.qty * row.rate
		row.net_amount = row.amount * (1 - flt(row.get("discount_percentage")) / 100)
	return row


def _with_items(record) -> list[tuple]:
	"""Each line of the record with its item, or None when the user can't pick that item."""
	from sales_one.stock import lines_for

	codes = item_codes(record.products)
	items = {item.name: item for item in lines_for([code for code in codes if code])}
	return [(row, items.get(code)) for code, row in zip(codes, record.products, strict=True)]
