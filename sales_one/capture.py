"""What the lead and deal forms share: finding who a mobile number belongs to (an open lead, an open deal,
or a contact of a known organisation), the lead temperature, and the products on a lead or deal."""

import frappe
from frappe import _
from frappe.utils import flt

from sales_one import scope
from sales_one.activity import DEAL, LEAD
from sales_one.phone import check_mobile

TEMPERATURES = ("Hot", "Warm", "Cold")
# Pranera's own mandatory Lead Temperature, a Custom Field from before CRM had one; the older
# leads and the visitor app use it, so a new lead gets the value in both
CUSTOM_TEMPERATURE = "custom_lead_temperature"
OPEN_TYPES = ("Open", "Ongoing", "On Hold")
TASK_TIME = "10:00:00"
# a lead's Job Title when none was typed, so the field is never left blank
NO_JOB_TITLE = "N/A"
# CRM Product's link to its ERPNext Item, where CRM's ERPNext Item sync is installed
ERPNEXT_ITEM_FIELD = "erpnext_item_code"


def match(mobile: str) -> dict:
	"""Who this mobile number is, in the order the CRM document sets (M7 duplicate rules)."""
	pattern = mobile_pattern(mobile)
	if not pattern:
		return {"kind": "new"}
	for doctype, kind in ((LEAD, "lead"), (DEAL, "deal")):
		row = open_record(doctype, pattern)
		if row:
			return {"kind": kind, "doctype": doctype, **row}
	contact = _contact(pattern)
	if contact:
		return {"kind": "contact", **contact}
	return {"kind": "new"}


def shown(found: dict | None) -> dict | None:
	"""What the form is told about a number that is already known. One person never gets two records,
	so the match looks at everyone's leads and deals; but a record the user doesn't reach is shown only
	as "already with <name>", never by its name, title or status."""
	if not found or found.get("kind") not in ("lead", "deal"):
		return found
	if scope.can(found["doctype"], found["name"]):
		return found
	return {
		"kind": found["kind"],
		"doctype": found["doctype"],
		"owner_name": found.get("owner_name"),
		"restricted": True,
	}


# --- input -----------------------------------------------------------------------------------------


def set_temperature(lead, temperature: str):
	"""Hot, Warm or Cold on the lead: CRM's field, and Pranera's own where the site has it."""
	lead.lead_temperature = temperature
	if lead.meta.has_field(CUSTOM_TEMPERATURE):
		lead.set(CUSTOM_TEMPERATURE, temperature)


def clean_mobile(value: str | None) -> str:
	"""A valid mobile number for its country code (phone.py), as typed."""
	return check_mobile(value)


def mobile_pattern(mobile: str | None) -> str | None:
	digits = "".join(c for c in (mobile or "") if c.isdigit())[-10:]
	# numbers are saved as typed ("+91 98430 12345"): the digits with anything between them
	return "%" + "%".join(digits) if len(digits) == 10 else None


# --- who it is -------------------------------------------------------------------------------------


def open_record(doctype: str, pattern: str) -> dict | None:
	statuses = frappe.get_all(f"{doctype} Status", filters={"type": ["in", OPEN_TYPES]}, pluck="name")
	filters = {"mobile_no": ["like", pattern], "status": ["in", statuses or [""]]}
	if doctype == LEAD:
		filters["converted"] = 0
	title_fields = ["lead_name", "organization"] if doctype == LEAD else ["organization", "lead_name"]
	owner_field = "lead_owner" if doctype == LEAD else "deal_owner"
	# every record, not only the salesperson's: one person must never get two leads (M7)
	rows = frappe.get_all(
		doctype,
		filters=filters,
		fields=["name", "status", owner_field, *title_fields],
		order_by="modified desc",
		limit=1,
	)
	if not rows:
		return None
	row = rows[0]
	owner = row.get(owner_field)
	return {
		"name": row.name,
		"status": row.status,
		"title": next((row.get(f) for f in title_fields if row.get(f)), None) or row.name,
		"organization": row.get("organization"),
		"owner_name": frappe.utils.get_fullname(owner) if owner else None,
	}


def _contact(pattern: str) -> dict | None:
	"""A contact with this number who belongs to a known organisation (a CRM Organization)."""
	# a contact's numbers live in its phone rows (Contact Phone); mobile_no only copies the primary one
	names = frappe.get_all(
		"Contact Phone",
		filters={"parenttype": "Contact", "phone": ["like", pattern]},
		pluck="parent",
		limit=5,
	)
	if not names:
		return None
	contacts = frappe.get_all(
		"Contact", filters={"name": ["in", names]}, fields=["name", "full_name", "company_name"]
	)
	for contact in contacts:
		organization = _organization_of(contact)
		if organization:
			return {
				"contact": contact.name,
				"title": contact.full_name or contact.name,
				"organization": organization,
			}
	return None


def _organization_of(contact) -> str | None:
	if contact.company_name and frappe.db.exists("CRM Organization", contact.company_name):
		return contact.company_name
	customers = frappe.get_all(
		"Dynamic Link",
		filters={"parenttype": "Contact", "parent": contact.name, "link_doctype": "Customer"},
		pluck="link_name",
	)
	for customer in customers:
		name = frappe.db.get_value("Customer", customer, "customer_name")
		if name and frappe.db.exists("CRM Organization", name):
			return name
	return None


# --- what it creates -------------------------------------------------------------------------------


def item_names(items: list[dict]) -> dict:
	"""{item code: item name} for the enabled items among the lines."""
	codes = list({row["item_code"] for row in items})
	if not codes:
		return {}
	return dict(
		frappe.get_all(
			"Item",
			filters={"name": ["in", codes], "disabled": 0},
			fields=["name", "item_name"],
			as_list=True,
		)
	)


def add_products(record, items: list[dict], names: dict):
	"""ERPNext items on the lead's or deal's own product list (CRM Products), with the amounts and totals
	CRM's own form would show, before tax. The rate is the one the salesperson typed (the lead form),
	else the list rate (Capture)."""
	from sales_one.stock import selling_rates

	rates = selling_rates([row["item_code"] for row in items])
	for row in items:
		name = names.get(row["item_code"]) or row["item_code"]
		rate = flt(row["rate"]) if row.get("rate") is not None else flt(rates.get(row["item_code"]))
		amount = flt(row["qty"]) * rate
		record.append(
			"products",
			{
				"product_code": _crm_product(row["item_code"], name),
				"product_name": name,
				"qty": row["qty"],
				"rate": rate,
				"amount": amount,
				"net_amount": amount,
			},
		)
	record.total = sum(flt(row.amount) for row in record.products)
	record.net_total = sum(flt(row.net_amount) or flt(row.amount) for row in record.products)


def _crm_product(item_code: str, item_name: str) -> str:
	"""The CRM Product for an ERPNext item, made the first time a salesperson captures it.

	With CRM's ERPNext link on, CRM refuses a CRM Product made directly ("Create an Item in ERPNext")
	and makes one only when an Item is created, so items older than the link have none. Then it is
	made by CRM's own Item sync, linked to its Item and with its rate and image, as if the Item were
	new. Without the link it is made plainly."""
	linked = frappe.get_meta("CRM Product").has_field(ERPNEXT_ITEM_FIELD)
	name = (linked and frappe.db.get_value("CRM Product", {ERPNEXT_ITEM_FIELD: item_code})) or (
		frappe.db.get_value("CRM Product", {"product_code": item_code})
	)
	if name:
		return name
	if linked and _crm_syncs_items():
		from crm.integrations.erpnext.item import after_insert as sync_item

		# a shared master, not the salesperson's own data: CRM's sync makes it for the system
		sync_item(frappe.get_doc("Item", item_code))
		name = frappe.db.get_value("CRM Product", {ERPNEXT_ITEM_FIELD: item_code})
		if name:
			return name
	# a shared master, not the salesperson's own data: made by the system for any capture
	return (
		frappe.get_doc({"doctype": "CRM Product", "product_code": item_code, "product_name": item_name})
		.insert(ignore_permissions=True)
		.name
	)


def _crm_syncs_items() -> bool:
	"""CRM's ERPNext Item to CRM Product sync is on (Frappe CRM 1.90 and later have it)."""
	try:
		from crm.integrations.erpnext.utils import should_sync
	except ImportError:
		return False
	return should_sync()


def attach_own_file(file_url: str, doctype: str, name: str):
	"""Attach an upload (a card photo, a bill) to a record; it must be the salesperson's own upload."""
	file_name = frappe.db.get_value("File", {"file_url": file_url, "owner": frappe.session.user}, "name")
	if not file_name:
		frappe.throw(_("That photo wasn't found among your uploads. Take the photo again."))
	file = frappe.get_doc("File", file_name)
	file.attached_to_doctype, file.attached_to_name = doctype, name
	file.save()
