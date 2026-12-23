"""A lead's own details, changed after it is saved (EditLead.vue).

- Who: anyone who may change the lead's status or products (sales_one/scope.py). A lead that became a
  deal is closed to edits: the deal has its own copy of the details, which an edit here wouldn't reach.
- What: the fields of the lead form, except the state and the city. A lead keeps only its region, and
  the region decides who sees the lead, so it stays as it was saved.
- Only what the user changed is checked and saved. An old lead without a temperature, or with a number
  typed another way, can still have its name corrected, and a teammate's change to another field stays.
"""

import frappe
from frappe import _

from sales_one import create, scope
from sales_one import gstin as lead_gstin
from sales_one.activity import DEAL, LEAD
from sales_one.capture import (
	NO_JOB_TITLE,
	TEMPERATURES,
	clean_mobile,
	mobile_pattern,
	open_record,
	set_temperature,
	shown,
)
from sales_one.email_check import check_email

FIELDS = (
	"first_name",
	"job_title",
	"organization",
	"mobile_no",
	"email",
	"source",
	"gstin",
	"lead_temperature",
)


def details(name: str) -> dict:
	"""What the edit form starts with: the fields it changes, and the region and event it only shows."""
	lead = _editable(name)
	return {
		"title": lead.organization or lead.lead_name or lead.name,
		"territory": lead.territory,
		"event_name": lead.get(create.EVENT_FIELD) or "",
		"values": _saved(lead),
	}


def save(name: str, values: dict) -> dict:
	"""Save the fields that differ from the lead's own. A new mobile number that is on an open deal
	saves nothing: the form gets that deal back, as the lead form does."""
	lead = _editable(name)
	saved = _saved(lead)
	typed = create._fields(values, FIELDS)
	changed = {field: typed[field] for field in FIELDS if field in values and typed[field] != saved[field]}
	if "mobile_no" in changed:
		changed["mobile_no"] = clean_mobile(changed["mobile_no"])
		deal = _open_deal(changed["mobile_no"], saved["mobile_no"])
		if deal:
			return {"existing": shown(deal)}
	for field, value in changed.items():
		_set(lead, field, value)
	if changed:
		scope.save(lead)
	return {"name": lead.name, "changed": sorted(changed)}


def _editable(name: str):
	lead = scope.doc(LEAD, name, "write")
	if lead.converted:
		frappe.throw(_("Lead {0} is a deal now, so its details can't be changed.").format(name))
	return lead


def _saved(lead) -> dict:
	"""The lead's details as the form shows them."""
	values = {field: (lead.get(field) or "").strip() for field in FIELDS if field != "gstin"}
	# a lead made in CRM can have the name in parts; Sales One's forms have one Name field
	parts = (lead.first_name, lead.middle_name, lead.last_name)
	values["first_name"] = " ".join(part.strip() for part in parts if part and part.strip())
	values["gstin"] = (lead.get(lead_gstin.FIELD) or "").strip()
	if values["job_title"] == NO_JOB_TITLE:
		values["job_title"] = ""
	return values


def _open_deal(mobile: str, before: str) -> dict | None:
	"""The open deal with this number, unless the lead had the same number, written another way."""
	pattern = mobile_pattern(mobile)
	if not pattern or pattern == mobile_pattern(before):
		return None
	deal = open_record(DEAL, pattern)
	return {"kind": "deal", "doctype": DEAL, **deal} if deal else None


def _set(lead, field: str, value: str):
	if field == "first_name":
		if not value:
			frappe.throw(_("Type the person's name."))
		lead.update({"first_name": value, "middle_name": None, "last_name": None})
	elif field == "job_title":
		lead.job_title = value or NO_JOB_TITLE
	elif field == "email":
		lead.email = check_email(value)
	elif field == "source":
		lead.source = create._source(value)
		create.set_event(lead)
	elif field == "gstin":
		if lead.meta.has_field(lead_gstin.FIELD):
			lead.set(lead_gstin.FIELD, lead_gstin.clean(value))
	elif field == "lead_temperature":
		if value not in TEMPERATURES:
			frappe.throw(_("Pick the lead temperature: Hot, Warm or Cold."))
		set_temperature(lead, value)
	else:
		lead.set(field, value)
