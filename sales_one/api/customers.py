"""Customers API for the Sales One app. The work is in sales_one/customers.py."""

import frappe

from sales_one import access, attendance, customers


@frappe.whitelist(methods=["GET"])
def search_customers(text: str | None = None, start: int = 0, view: str = "all") -> dict:
	attendance.require_started_day()
	frappe.has_permission("Customer", "read", throw=True)
	return customers.search(text, max(int(start), 0), view)


@frappe.whitelist(methods=["GET"])
def get_customer(name: str) -> dict:
	"""The 360 view; customers.customer checks the caller may read this customer."""
	attendance.require_started_day()
	return customers.customer(name)


@frappe.whitelist(methods=["GET"])
def get_documents(kind: str = "quotes") -> list[dict]:
	attendance.require_started_day()
	doctype = {"quotes": "Quotation", "orders": "Sales Order"}.get(kind)
	if not doctype:
		frappe.throw(frappe._("Pick quotes or orders, not {0}.").format(kind))
	frappe.has_permission(doctype, "read", throw=True)
	return customers.documents(frappe.session.user, kind, access.is_manager())
