"""Create API for Sales One's create sheet (the plus button). The work is in sales_one/create.py."""

import frappe
from frappe.rate_limiter import rate_limit

from sales_one import access, create, customer_setup, deal_customer, products
from sales_one import gstin as lead_gstin
from sales_one.api.capture import LOOKUPS_A_MINUTE


@frappe.whitelist(methods=["GET"])
def get_options() -> dict:
	access.require_user()
	return create.options()


@frappe.whitelist(methods=["GET"])
@rate_limit(limit=LOOKUPS_A_MINUTE, seconds=60)
def lookup_mobile(mobile: str) -> dict:
	"""Open records and ERPNext customers with this number, for filling the lead form."""
	access.require_user()
	frappe.has_permission("CRM Lead", "create", throw=True)
	return create.lookup(mobile)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=LOOKUPS_A_MINUTE, seconds=60)
def organization_for_gstin(gstin: str) -> dict:
	"""The Organization name for a GSTIN typed on the lead form (an existing customer's, else the GST
	portal's legal name). POST: a new GSTIN is a paid call to the GST portal."""
	access.require_user()
	frappe.has_permission("CRM Lead", "create", throw=True)
	return lead_gstin.organization_for(gstin)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=LOOKUPS_A_MINUTE, seconds=60)
def check_customer_gstin(gstin: str) -> dict:
	"""The convert wizard's GSTIN step: customers with the GSTIN, else the GST portal's details (Pranera
	CRM's check, through Sales One's own lookup site when one is set)."""
	access.require_user()
	return lead_gstin.check(gstin)


@frappe.whitelist(methods=["POST"])
def create_lead(values: dict) -> dict:
	_require("CRM Lead")
	return create.lead(values)


@frappe.whitelist(methods=["GET"])
def get_record_products(doctype: str, name: str) -> list[dict]:
	"""A deal's or lead's products with their saved quantity and rate (products.lines checks read access)."""
	access.require_user()
	return products.lines(doctype, name)


@frappe.whitelist(methods=["POST"])
def set_record_products(doctype: str, name: str, items: list) -> dict:
	"""Replace a deal's or lead's products (products.save checks write access)."""
	access.require_user()
	return products.save(doctype, name, items)


@frappe.whitelist(methods=["GET"])
def get_deal_customer_setup(deal: str) -> dict:
	"""The customer wizard for a deal made without a customer (customer_setup checks write access)."""
	access.require_user()
	return customer_setup.deal_context(deal)


@frappe.whitelist(methods=["POST"])
def link_deal_customer(deal: str, customer: str) -> dict:
	"""Use an existing customer, found by its GSTIN, for the deal (customer_setup checks access)."""
	access.require_user()
	return customer_setup.link_customer(deal, customer)


@frappe.whitelist(methods=["POST"])
def convert_lead_for_customer(
	lead: str, deal: dict, customer: str, existing_contact: str | None = None
) -> dict:
	"""Make a lead a deal for an existing customer, with the customer's details (Pranera CRM's convert
	checks write access on the lead)."""
	access.require_user()
	return customer_setup.convert_for_customer(lead, deal, customer, existing_contact)


@frappe.whitelist(methods=["GET"])
def get_customer_for_deal(customer: str) -> dict:
	"""What a deal takes from an existing customer, for the convert wizard's review (checks read access)."""
	access.require_user()
	return deal_customer.details(customer)


@frappe.whitelist(methods=["POST"])
def create_follow_up(values: dict) -> dict:
	_require("CRM Task")
	return create.follow_up(values)


def _require(doctype: str, right: str = "create"):
	access.require_user()
	frappe.has_permission(doctype, "create", throw=True)
	if right != "create":
		frappe.has_permission(doctype, right, throw=True)
