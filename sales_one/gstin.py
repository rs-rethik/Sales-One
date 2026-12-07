"""A lead's GSTIN, which is optional.

The rep can type the GSTIN on New lead or Capture. It fills the lead's Organization, state and city:
- a customer already has the GSTIN: its name, place and contact, read from the customer;
- else the legal name and state on the GST portal, and the city from the address's pincode.
The GSTIN is kept on the lead (custom_gstin). Nothing else is made from it at this stage: no
Customer, Address or Contact. When the lead becomes a deal, the customer wizard starts from this GSTIN and makes the
customer with the portal's address (CustomerWizard.vue, Pranera CRM's API).
"""

import re
from contextlib import contextmanager

import frappe
from frappe import _

from sales_one import places

FIELD = "custom_gstin"
# site_config.json: a site whose GST lookup Sales One uses ({url, api_key, api_secret}), on a site
# without GST API credentials of its own. Only Sales One reads it; CRM's own forms keep the site's.
OWN_LOOKUP_SITE = "sales_one_gstin_lookup_site"
GSTIN_FORMAT = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")


def clean(value: str | None) -> str:
	"""The GSTIN in capitals without spaces, or "" when none was typed. A wrong one stops the save."""
	gstin = re.sub(r"\s", "", value or "").upper()
	if gstin and not GSTIN_FORMAT.match(gstin):
		frappe.throw(_("GSTIN {0} isn't valid: it has 15 letters and digits.").format(frappe.bold(gstin)))
	return gstin


def set_on(lead, gstin: str):
	"""Keep the GSTIN on a new lead (the field comes with Sales One's fixtures)."""
	if gstin and lead.meta.has_field(FIELD):
		lead.set(FIELD, gstin)


def of_lead(lead: str | None) -> str:
	"""The GSTIN kept on a lead, or "" (no lead, or the field isn't there)."""
	if not lead or not frappe.get_meta("CRM Lead").has_field(FIELD):
		return ""
	return frappe.db.get_value("CRM Lead", lead, FIELD) or ""


def organization_for(gstin: str) -> dict:
	"""The Organization name for a GSTIN, for the lead form. Reads only: nothing is created."""
	gstin = clean(gstin)
	if not gstin:
		frappe.throw(_("Type the GSTIN."))
	if "pranera_crm" not in frappe.get_installed_apps():
		frappe.throw(_("GSTIN lookup needs the Pranera CRM app. Type the company name instead."))
	# Pranera CRM's check: customers with the GSTIN first; only a new GSTIN goes to the GST portal
	result = check(gstin)
	existing = result.get("existing") or []
	if existing:
		customer = existing[0]
		# all of it is on the customer already: its place and its contact, no outside call
		return {
			"gstin": gstin,
			"organization": customer.get("organization") or customer.get("customer_name"),
			"customer": customer.get("customer"),
			"status": "",
			**places.of_customer(customer.get("customer"), customer.get("addresses") or [], gstin),
			"contact": _contact(customer.get("contacts") or []),
		}
	registered = result.get("registered") or {}
	name = registered.get("legal_name") or registered.get("business_name") or ""
	if not name:
		frappe.throw(_("The GST portal has no name for {0}. Type the company name instead.").format(gstin))
	return {
		"gstin": gstin,
		# Organization names are in capitals (Pranera CRM's organization_caps)
		"organization": name.upper(),
		"customer": None,
		"status": registered.get("status") or "",
		**places.of_gst_address(registered.get("address") or {}),
		# the GST portal has no people
		"contact": None,
	}


def check(gstin: str) -> dict:
	"""Pranera CRM's GSTIN check (customers with it, else the GST portal), through Sales One's own
	lookup site when one is set. Used by the lead form and by Sales One's convert wizard."""
	from pranera_crm.erpnext_customer import check_gstin

	with _own_lookup_site():
		return check_gstin(gstin)


@contextmanager
def _own_lookup_site():
	"""Point Pranera CRM's lookup (it reads gstin_lookup_site) at Sales One's own site for this call.
	frappe.local.conf is this request's own copy of the site config, so no other request sees it."""
	own = frappe.conf.get(OWN_LOOKUP_SITE)
	if not own:
		yield
		return
	missing = object()
	before = frappe.local.conf.get("gstin_lookup_site", missing)
	frappe.local.conf["gstin_lookup_site"] = own
	try:
		yield
	finally:
		if before is missing:
			frappe.local.conf.pop("gstin_lookup_site", None)
		else:
			frappe.local.conf["gstin_lookup_site"] = before


def _contact(contacts: list[dict]) -> dict | None:
	"""The customer's first contact with a name: what the lead form fills in when it is empty."""
	row = next((c for c in contacts if c.get("full_name")), None)
	return {"name": row.get("full_name"), "email": row.get("email_id") or ""} if row else None
