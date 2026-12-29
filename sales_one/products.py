"""The products on a lead or deal after it is made: the salesperson adds, removes or changes them with the
same picker as the lead form (RecordProducts.vue)."""

import frappe
from frappe import _

from sales_one import scope
from sales_one.activity import DEAL, LEAD
from sales_one.capture import add_products, item_names
from sales_one.create import checked_products


def lines(doctype: str, name: str) -> list[dict]:
	"""The record's ERPNext products as the picker's lines, with the quantity and rate saved."""
	from sales_one.stock_board import _swatches

	swatches = _swatches()
	# an item on two lines comes back as two, so that saving doesn't drop one
	return [
		{
			"item_code": item.name,
			"item_name": item.item_name or item.name,
			"fabric": item.get("commercial_name") or item.item_name or item.name,
			"colour": item.get("color") or "",
			"width": item.get("width") or "",
			"hex": swatches.of(item.get("color")),
			"uom": item.stock_uom,
			"available": item.available,
			"qty": row.qty,
			"rate": row.rate,
		}
		for row, item in _with_items(scope.doc(_checked(doctype), name))
		if item
	]


def save(doctype: str, name: str, rows) -> dict:
	"""Replace the lines the picker showed with its own. A line it can't show stays as it is: one typed in
	CRM's own form, or one whose item is disabled or gone."""
	record = scope.doc(_checked(doctype), name, "write")
	items = checked_products(rows)
	names = item_names(items)
	for index, row in enumerate(items, start=1):
		if row["item_code"] not in names:
			frappe.throw(_("Product {0}: item {1} wasn't found.").format(index, row["item_code"]))
	record.products = [row for row, item in _with_items(record) if not item]
	add_products(record, items, names)
	scope.save(record)
	return {"count": len(record.products)}


def _checked(doctype: str) -> str:
	if doctype not in (DEAL, LEAD):
		frappe.throw(_("Products are changed only on a deal or a lead, not {0}.").format(doctype))
	return doctype


def _with_items(record) -> list[tuple]:
	"""Each line of the record with its item, or None when the user can't pick that item."""
	from sales_one.stock import lines_for

	codes = _item_codes(record)
	items = {item.name: item for item in lines_for(list(codes.values()))}
	return [(row, items.get(codes.get(row.product_code))) for row in record.products]


def _item_codes(record) -> dict:
	"""{CRM Product: its ERPNext item} for the record's products."""
	products = [row.product_code for row in record.products if row.product_code]
	if not products:
		return {}
	return dict(
		frappe.get_all(
			"CRM Product",
			filters={"name": ["in", products], "product_code": ["is", "set"]},
			fields=["name", "product_code"],
			as_list=True,
		)
	)
