"""The ERPNext customer behind a deal, and the customer wizard Sales One shows when a lead becomes a
deal (or when a deal has no customer yet).

The wizard's rules, questions and the customer it makes are Pranera CRM's ("Convert to Deal
wizard", the pranera_crm app): Sales One shows its own mobile screens and calls pranera_crm's API,
so both apps make customers the same way. Without pranera_crm, or with CRM's ERPNext link switched
off, there is no wizard and a lead converts the plain CRM way.
"""

import frappe
from frappe import _

from sales_one import deal_customer, scope
from sales_one import gstin as lead_gstin
from sales_one.activity import DEAL


def wizard_available() -> bool:
	"""pranera_crm installed, and CRM's ERPNext link on (it makes the customer)."""
	if "pranera_crm" not in frappe.get_installed_apps():
		return False
	from pranera_crm.settings import is_erpnext_customer_enabled

	return is_erpnext_customer_enabled()


def customer_of_deal(deal) -> str | None:
	"""The deal's ERPNext customer: the one linked to it (by the wizard or CRM's own link), else the
	customer named like its organization. Only a customer the user may read."""
	linked = []
	meta = frappe.get_meta(DEAL)
	linked += [deal.get(field) for field in deal_customer.CUSTOMER_LINKS if meta.has_field(field)]
	linked = [name for name in linked if name]
	if frappe.get_meta("Customer").has_field("crm_deal"):
		linked += frappe.get_list(
			"Customer", filters={"crm_deal": deal.name}, pluck="name", limit_page_length=1
		)
	for name in linked:
		if frappe.db.exists("Customer", name) and frappe.has_permission("Customer", "read", name):
			return name
	if not deal.get("organization"):
		return None
	named = frappe.get_list(
		"Customer", filters={"customer_name": deal.organization}, pluck="name", limit_page_length=1
	)
	return named[0] if named else None


def deal_context(name: str) -> dict:
	"""What the wizard needs to set up the customer of a deal made without one."""
	if not wizard_available():
		frappe.throw(_("Setting up a customer needs Pranera CRM's wizard and CRM's ERPNext link."))
	from pranera_crm.erpnext_customer import get_context

	scope.check_mine(DEAL, name, _("set up this deal's customer"))
	deal = frappe.get_doc(DEAL, name)
	return {
		"deal": {
			"name": deal.name,
			"organization": deal.organization,
			"lead_name": deal.lead_name,
			"mobile_no": deal.mobile_no,
			"email": deal.email,
			# the GSTIN typed on the lead the deal came from: the wizard starts from it
			"gstin": lead_gstin.of_lead(deal.lead),
		},
		"customer": customer_of_deal(deal),
		"setup": get_context(deal.organization),
	}


def link_customer(deal: str, customer: str) -> dict:
	"""Use an existing customer (found by its GSTIN) for a deal: nothing is created or changed on it."""
	if not wizard_available():
		frappe.throw(_("Linking a customer needs Pranera CRM's wizard and CRM's ERPNext link."))
	from pranera_crm.erpnext_customer import link_existing_customer

	scope.check_mine(DEAL, deal, _("set up this deal's customer"))
	frappe.get_doc("Customer", customer).check_permission("read")
	link_existing_customer(deal, customer)
	deal_customer.fill(deal, customer)
	return {"customer": customer}


def convert_for_customer(
	lead: str, deal: dict, customer: str, existing_contact: str | None, lead_updates: dict | None = None
) -> dict:
	"""A lead becomes a deal for an existing customer (Pranera CRM's conversion), and the deal takes
	the customer's details in the same request (deal_customer.py). ``lead_updates``: what the wizard
	changed about the lead's person: a mobile number added, an email left out."""
	if not wizard_available():
		frappe.throw(_("Converting for a customer needs Pranera CRM's wizard and CRM's ERPNext link."))
	from pranera_crm.api import convert

	frappe.get_doc("Customer", customer).check_permission("read")
	result = convert(
		lead=lead,
		deal=deal,
		existing_contact=existing_contact,
		existing_customer=customer,
		lead_updates=lead_updates or {},
	)
	deal_customer.fill(result["deal"], customer)
	return result
