"""The ERPNext item behind each product line of a lead or deal.

A line made in CRM's form on Pranera's sites names its item in Item Code (custom_item_code); a line without
it has only the CRM Product, whose product_code is the item's.
"""

import frappe

ITEM_FIELD = "custom_item_code"
ITEM_NAME_FIELD = "custom_item_name"


def item_codes(rows) -> list[str | None]:
	"""One item code per line, in order; None for a line without one."""
	products = {row.product_code for row in rows if row.product_code and not row.get(ITEM_FIELD)}
	codes = (
		dict(
			frappe.get_all(
				"CRM Product",
				filters={"name": ["in", list(products)], "product_code": ["is", "set"]},
				fields=["name", "product_code"],
				as_list=True,
			)
		)
		if products
		else {}
	)
	return [row.get(ITEM_FIELD) or codes.get(row.product_code) for row in rows]


def item_values(item_code: str, item_name: str) -> dict:
	"""The item on a new line, where the site's lines have the fields for it."""
	meta = frappe.get_meta("CRM Products")
	values = {ITEM_FIELD: item_code, ITEM_NAME_FIELD: item_name}
	return {field: value for field, value in values.items() if meta.has_field(field)}
