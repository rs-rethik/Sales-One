"""The products on a lead or deal after it is made: the salesperson adds, removes or changes them with the
same catalogue as the lead form (RecordProducts.vue)."""

import frappe
from frappe import _

from sales_one import scope
from sales_one.activity import DEAL, LEAD
from sales_one.capture import add_products, item_names
from sales_one.create import checked_products


def lines(doctype: str, name: str) -> list[dict]:
	"""The record's ERPNext products as the catalogue's cart lines, with the quantity and rate saved."""
	from sales_one.stock import lines_for

	record = scope.doc(_checked(doctype), name)
	codes = _item_codes(record)
	saved = {}
	for row in record.products:
		code = codes.get(row.product_code)
		if code and code not in saved:
			saved[code] = row
	return [
		{
			"item_code": item.name,
			"item_name": item.item_name or item.name,
			"uom": item.stock_uom,
			"available": item.available,
			"image": item.image or "",
			"qty": saved[item.name].qty,
			"rate": saved[item.name].rate,
		}
		for item in lines_for(list(saved))
	]


def save(doctype: str, name: str, rows) -> dict:
	"""Replace the record's ERPNext products with the cart. A product that is not an ERPNext item (added
	in CRM's own form) stays as it is."""
	record = scope.doc(_checked(doctype), name, "write")
	items = checked_products(rows)
	names = item_names(items)
	for index, row in enumerate(items, start=1):
		if row["item_code"] not in names:
			frappe.throw(_("Product {0}: item {1} wasn't found.").format(index, row["item_code"]))
	codes = _item_codes(record)
	record.products = [row for row in record.products if not codes.get(row.product_code)]
	add_products(record, items, names)
	scope.save(record)
	return {"count": len(record.products)}


def _checked(doctype: str) -> str:
	if doctype not in (DEAL, LEAD):
		frappe.throw(_("Products are changed only on a deal or a lead, not {0}.").format(doctype))
	return doctype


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
