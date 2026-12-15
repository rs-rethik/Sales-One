"""Create API for Sales One's lead form. The work is in sales_one/create.py."""

import frappe
from frappe.rate_limiter import rate_limit

from sales_one import access, create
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
def create_lead(values: dict) -> dict:
	access.require_user()
	frappe.has_permission("CRM Lead", "create", throw=True)
	return create.lead(values)
