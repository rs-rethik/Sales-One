"""One search for the whole app: leads, deals, customers and items, a few of each.

Each kind is read with get_list, so the caller sees only what they may read; kinds they can't read
are left out.
"""

import frappe

from sales_one.customers import gstin_fields

PER_KIND = 5
KINDS = [
	# (key, doctype, fields searched, fields returned, extra filters)
	(
		"deals",
		"CRM Deal",
		["name", "organization", "lead_name", "mobile_no"],
		["name", "organization", "lead_name", "status"],
		{},
	),
	(
		"leads",
		"CRM Lead",
		["name", "lead_name", "organization", "mobile_no"],
		["name", "lead_name", "organization", "status"],
		{"converted": 0},
	),
	(
		"customers",
		"Customer",
		["name", "customer_name", "mobile_no"],
		["name", "customer_name", "territory"],
		{"disabled": 0},
	),
	(
		"items",
		"Item",
		["name", "item_name"],
		["name", "item_name", "item_group"],
		{"disabled": 0, "is_stock_item": 1, "has_variants": 0},
	),
]


def everything(text: str) -> dict:
	words = [w.replace("%", "") for w in (text or "").split() if w.replace("%", "")]
	if not words:
		return {key: [] for key, *_ in KINDS}
	pattern = f"%{'%'.join(words)}%"
	result = {}
	for key, doctype, searched, fields, filters in KINDS:
		if not frappe.has_permission(doctype, "read"):
			result[key] = []
			continue
		if key == "customers":
			searched = [*searched, *gstin_fields()]
		result[key] = frappe.get_list(
			doctype,
			filters=filters,
			or_filters={f: ["like", pattern] for f in searched},
			fields=fields,
			order_by="modified desc",
			limit_page_length=PER_KIND,
		)
	return result


def by_mobile(mobile: str) -> list[dict]:
	"""Leads and deals with this mobile number (last 10 digits), so a new lead isn't made twice."""
	digits = "".join(c for c in (mobile or "") if c.isdigit())[-10:]
	if len(digits) < 10:
		return []
	# numbers are saved as typed ("+91 98430 12345"): match the digits with anything between them
	pattern = "%" + "%".join(digits)
	found = []
	for doctype, title in (("CRM Deal", "organization"), ("CRM Lead", "lead_name")):
		if not frappe.has_permission(doctype, "read"):
			continue
		for row in frappe.get_list(
			doctype,
			filters={"mobile_no": ["like", pattern]},
			fields=["name", "status", title],
			limit_page_length=PER_KIND,
		):
			found.append(
				{
					"doctype": doctype,
					"name": row.name,
					"status": row.status,
					"title": row.get(title) or row.name,
				}
			)
	return found
