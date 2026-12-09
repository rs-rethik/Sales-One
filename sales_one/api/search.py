"""Search API for the Sales One app. The work is in sales_one/search.py."""

import frappe

from sales_one import access, search


@frappe.whitelist(methods=["GET"])
def search_everything(text: str) -> dict:
	access.require_user()
	return search.everything(text)
