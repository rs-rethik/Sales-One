"""The lead page's API for the Sales One app. The work is in sales_one/record.py."""

import frappe

from sales_one import access, record


@frappe.whitelist(methods=["GET"])
def get_record(doctype: str, name: str) -> dict:
	"""A lead with its timeline, products and files (record.get checks read access)."""
	access.require_user()
	return record.get(doctype, name)
