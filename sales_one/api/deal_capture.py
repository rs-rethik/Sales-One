"""Quick deal capture API (the New deal form). The work is in sales_one/deal_capture.py."""

import frappe

from sales_one import access, deal_capture, deal_mto
from sales_one.api.stock import _require_stock_access


def _require_deal():
	access.require_user()
	frappe.has_permission("CRM Deal", "create", throw=True)


@frappe.whitelist(methods=["GET"])
def get_deal_options() -> dict:
	_require_deal()
	return deal_capture.options()


@frappe.whitelist(methods=["GET"])
def get_deal_customers(text: str | None = None) -> dict:
	"""The customer sheet: the user's recent customers, or the customers the text finds."""
	access.require_user()
	frappe.has_permission("Customer", "read", throw=True)
	return deal_capture.find_customers(text)


@frappe.whitelist(methods=["GET"])
def get_deal_customer(name: str) -> dict:
	"""The picked customer's card: long-overdue dues and its contacts."""
	access.require_user()
	return deal_capture.customer(name)


@frappe.whitelist(methods=["GET"])
def get_deal_fabrics(customer: str | None = None, text: str | None = None) -> dict:
	"""The Add fabric sheet: fabrics the customer bought before, or what the text finds."""
	_require_stock_access()
	return deal_capture.fabrics(customer, text)


@frappe.whitelist(methods=["GET"])
def get_deal_colour(fabric: str, uom: str, colour: str | None = None, customer: str | None = None) -> dict:
	"""One colour's dias with stock, and what each was last billed to the customer."""
	_require_stock_access()
	return deal_capture.colour(fabric, colour, uom, customer)


@frappe.whitelist(methods=["POST"])
def create_quick_deal(values: dict) -> dict:
	"""Save the deal, its next-action task and its remarks."""
	_require_deal()
	return deal_capture.save(values)


@frappe.whitelist(methods=["POST"])
def request_deal_mto(deal: str) -> dict:
	"""After the customer set-up: raise the MTO requests of a deal saved for a new customer
	(deal_mto checks the deal is the caller's)."""
	access.require_user()
	return deal_mto.raise_pending(deal)
