"""Create API for Sales One's create sheet (the plus button). The work is in sales_one/create.py."""

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit

from sales_one import (
	access,
	create,
	customer_setup,
	deal_customer,
	documents,
	expenses,
	order_edit,
	order_flow,
	order_invoices,
	products,
	selling,
)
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


@frappe.whitelist(methods=["GET"])
def search_organizations(text: str | None = None) -> list[dict]:
	access.require_user()
	frappe.has_permission("CRM Organization", "read", throw=True)
	return create.organizations(text)


@frappe.whitelist(methods=["GET"])
def get_deal_options() -> dict:
	access.require_user()
	frappe.has_permission("CRM Deal", "create", throw=True)
	return create.deal_options()


@frappe.whitelist(methods=["GET"])
def get_organization(name: str) -> dict:
	"""An organisation's details and people, for the deal form (create checks read access)."""
	access.require_user()
	return create.organization_details(name)


@frappe.whitelist(methods=["GET"])
def search_contacts(text: str | None = None, organization: str | None = None) -> list[dict]:
	access.require_user()
	frappe.has_permission("Contact", "read", throw=True)
	return create.contacts(text, organization)


@frappe.whitelist(methods=["POST"])
def create_lead(values: dict) -> dict:
	_require("CRM Lead")
	return create.lead(values)


@frappe.whitelist(methods=["POST"])
def create_deal(values: dict) -> dict:
	_require("CRM Deal")
	return create.deal(values)


@frappe.whitelist(methods=["POST"])
def create_quotation(values: dict) -> dict:
	_require("Quotation", "submit")
	return create.quotation(values)


@frappe.whitelist(methods=["POST"])
def create_sales_order(values: dict) -> dict:
	_require("Sales Order")
	return create.sales_order(values)


@frappe.whitelist(methods=["GET"])
def get_document(doctype: str, name: str) -> dict:
	"""One quotation or sales order with its links (documents.document checks read access)."""
	access.require_user()
	return documents.document(doctype, name)


@frappe.whitelist(methods=["GET"])
def get_order_invoice(order: str, name: str) -> dict:
	"""What one invoice delivered of a sales order, without prices (order_invoices.detail checks read access)."""
	access.require_user()
	return order_invoices.detail(order, name)


@frappe.whitelist(methods=["GET"])
def get_order_edit(name: str) -> dict:
	"""A draft sales order as the edit form starts (order_edit checks who may change it)."""
	access.require_user()
	return order_edit.start(name)


@frappe.whitelist(methods=["POST"])
def get_order_edit_totals(name: str, values: dict) -> dict:
	"""The taxes and totals the changed lines would have. Nothing is saved."""
	access.require_user()
	return order_edit.totals(name, values)


@frappe.whitelist(methods=["POST"])
def update_sales_order(name: str, values: dict) -> dict:
	access.require_user()
	return order_edit.save(name, values)


@frappe.whitelist(methods=["POST"])
def take_order_step(
	name: str, action: str, state: str, note: str | None = None, reason: str | None = None
) -> None:
	"""Approve, reject or otherwise move a sales order in its workflow (order_flow checks who may)."""
	access.require_user()
	order_flow.act(name, action, state, note, reason)


@frappe.whitelist(methods=["GET"])
def get_selling_start(doctype: str, party_doctype: str | None = None, party: str | None = None) -> dict:
	"""What a new quotation or sales order for a deal starts with: the lines, the fields the site makes mandatory and the next step (selling.start checks read access)."""
	if doctype not in ("Quotation", "Sales Order"):
		frappe.throw(_("Only a quotation or a sales order starts here."))
	_require(doctype)
	return selling.start(doctype, {"doctype": party_doctype, "name": party})


@frappe.whitelist(methods=["POST"])
def get_selling_totals(doctype: str, values: dict) -> dict:
	"""The taxes and totals for a new quotation's or order's lines, worked out by ERPNext and not saved
	(the documents check read access). POST: the lines can be many."""
	if doctype not in ("Quotation", "Sales Order"):
		frappe.throw(_("Only a quotation or a sales order has totals here."))
	_require(doctype)
	return selling.totals(doctype, values)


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
	lead: str,
	deal: dict,
	customer: str,
	existing_contact: str | None = None,
	lead_updates: dict | None = None,
) -> dict:
	"""Make a lead a deal for an existing customer, with the customer's details (Pranera CRM's convert
	checks write access on the lead)."""
	access.require_user()
	return customer_setup.convert_for_customer(lead, deal, customer, existing_contact, lead_updates)


@frappe.whitelist(methods=["GET"])
def get_customer_for_deal(customer: str) -> dict:
	"""What a deal takes from an existing customer, for the convert wizard's review (checks read access)."""
	access.require_user()
	return deal_customer.details(customer)


@frappe.whitelist(methods=["POST"])
def create_follow_up(values: dict) -> dict:
	_require("CRM Task")
	return create.follow_up(values)


@frappe.whitelist(methods=["POST"])
def create_expense(values: dict) -> dict:
	_require("Expense Claim")
	return expenses.claim(values)


def _require(doctype: str, right: str = "create"):
	access.require_user()
	frappe.has_permission(doctype, "create", throw=True)
	if right != "create":
		frappe.has_permission(doctype, right, throw=True)
