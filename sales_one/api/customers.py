"""Customers API for the Sales One app. The work is in sales_one/customers.py."""

import frappe

from sales_one import access, customers, document_list


@frappe.whitelist(methods=["GET"])
def search_customers(
	text: str | None = None,
	start: int = 0,
	view: str = "all",
	sort: str = "customer_name",
	descending: bool = False,
	limit: int = 0,
) -> dict:
	access.require_user()
	frappe.has_permission("Customer", "read", throw=True)
	return customers.search(text, max(int(start), 0), view, sort, descending, limit)


@frappe.whitelist(methods=["GET"])
def get_customer(name: str) -> dict:
	"""The 360 view; customers.customer checks the caller may read this customer."""
	access.require_user()
	return customers.customer(name)


@frappe.whitelist(methods=["GET"])
def get_document_list(
	kind: str = "quotes",
	view: str = "all",
	reach: str = "all",
	text: str | None = None,
	sort: str = "transaction_date",
	descending: bool = True,
	start: int = 0,
	limit: int = 0,
) -> dict:
	"""A page of the quotations or sales orders. A manager sees everyone's, the others their own."""
	access.require_user()
	doctype = document_list.DOCTYPES.get(kind)
	if not doctype:
		frappe.throw(frappe._("Pick quotes or orders, not {0}.").format(kind))
	frappe.has_permission(doctype, "read", throw=True)
	mine = reach == "mine" or not access.is_manager()
	return document_list.page(frappe.session.user, kind, view, mine, text, sort, descending, start, limit)
