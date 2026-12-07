"""The AI of Pranera Connect tags each customer message with a Periskope Tag. Sales One's Chat filters
on four of them: add those, and turn off the two old tags that they replace. Runs again without harm:
a tag that exists is left as it is, so a manager's later edits stay."""

import frappe

TAG = "Periskope Tag"
NEW_TAGS = (
	(
		"new_order",
		"the customer places, confirms or repeats an order, or says what they want to buy now.",
		"Enquiry",
	),
	(
		"stock_enquiry",
		"the customer asks whether a product, count, shade or quantity is in stock or how soon it is ready.",
		"Enquiry",
	),
	(
		"price_enquiry",
		"the customer asks for a price, rate or quotation, or pushes back on a price or asks for a discount.",
		"Enquiry",
	),
	(
		"order_status",
		"the customer asks about an order already placed: confirmed, packed, dispatched, its date or its "
		"papers. A late order is delivery_delay.",
		None,
	),
)
REPLACED = ("order_or_enquiry", "price_negotiation")
FIRST_SORT_ORDER = 51


def execute():
	if not frappe.db.exists("DocType", TAG):
		return
	for position, (name, description, group) in enumerate(NEW_TAGS):
		if frappe.db.exists(TAG, name):
			continue
		frappe.get_doc(
			{
				"doctype": TAG,
				"tag_name": name,
				"active": 1,
				"sort_order": FIRST_SORT_ORDER + position,
				"dashboard_group": group,
				"description": description,
			}
		).insert(ignore_permissions=True)  # a patch, run by the system
	for name in REPLACED:
		if frappe.db.exists(TAG, name):
			doc = frappe.get_doc(TAG, name)
			doc.active = 0
			doc.save(ignore_permissions=True)  # a patch, run by the system
