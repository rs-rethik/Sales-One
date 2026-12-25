"""Customers API for the Sales One app. The work is in sales_one/customers.py."""

import frappe

from sales_one import access, customers


@frappe.whitelist(methods=["GET"])
def search_customers(text: str | None = None, start: int = 0, view: str = "all") -> dict:
	access.require_user()
	frappe.has_permission("Customer", "read", throw=True)
	return customers.search(text, max(int(start), 0), view)
