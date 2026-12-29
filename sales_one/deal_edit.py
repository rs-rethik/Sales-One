"""A deal's own details, changed after it is saved (EditDeal.vue).

- Who: anyone who may change the deal's status or products (sales_one/scope.py).
- What: its main contact, expected closing date, source and probability. Its customer stays: quotations
  and orders were made for it. Its value is worked out from its products, which have their own editor.
- Only what the user changed is checked and saved, as for a lead (lead_edit.py): an old deal whose closing
  date has passed can still have its contact corrected.
"""

import frappe
from frappe import _
from frappe.utils import cstr, flt

from sales_one import closing_date, create, deal_capture, deal_customer, scope
from sales_one.activity import DEAL
from sales_one.capture import clean_mobile, mobile_pattern
from sales_one.customer_setup import customer_of_deal
from sales_one.email_check import check_email

PERSON = ("first_name", "last_name", "mobile_no", "email", "designation")


def details(name: str) -> dict:
	"""What the edit form starts with: the fields it changes, and what it shows or offers beside them."""
	deal = scope.doc(DEAL, name, "write")
	return {
		"title": deal.organization or deal.lead_name or deal.name,
		"organization": deal.organization,
		"territory": deal.territory,
		"needs_closing_date": closing_date.needed(),
		"contacts": _contacts(deal),
		"values": _saved(deal),
	}


def save(name: str, values: dict) -> dict:
	"""Save the fields that differ from the deal's own. ``contact`` is one the form offered; a new person
	comes as ``person``. ``known`` names the saved contact used because it has that number or email."""
	deal = scope.doc(DEAL, name, "write")
	saved = _saved(deal)
	changed = {
		field: values[field]
		for field in ("expected_closure_date", "source", "contact")
		if field in values and cstr(values[field]) != saved[field]
	}
	if "probability" in values and flt(values["probability"]) != saved["probability"]:
		changed["probability"] = flt(values["probability"])
	known = None
	if "expected_closure_date" in changed:
		deal.expected_closure_date = closing_date.check(changed["expected_closure_date"])
	if "source" in changed:
		deal.source = create._source(changed["source"])
	if "probability" in changed:
		if not 0 <= changed["probability"] <= 100:
			frappe.throw(_("The probability is between 0 and 100."))
		deal.probability = changed["probability"]
	if values.get("person"):
		changed["contact"], known = _person(deal, values["person"])
	elif "contact" in changed and changed["contact"] not in [row["name"] for row in _contacts(deal)]:
		frappe.throw(_("Pick a contact of this customer, or add a new one."))
	if changed.get("contact"):
		deal_customer._make_main_contact(deal, deal_customer._contact(changed["contact"]))
	if changed:
		scope.save(deal)
	return {"name": deal.name, "changed": sorted(changed), "known": known}


def _saved(deal) -> dict:
	main = next((row.contact for row in deal.contacts if row.is_primary), "")
	return {
		"expected_closure_date": cstr(deal.expected_closure_date),
		"source": deal.source or "",
		"probability": flt(deal.probability),
		"contact": main or "",
	}


def _contacts(deal) -> list[dict]:
	"""The people on the deal, then the customer's other contacts the user may read."""
	names = [row.contact for row in deal.contacts if row.contact]
	on_deal = {
		row.name: row
		for row in frappe.get_all(
			"Contact",
			filters={"name": ["in", names or [""]]},
			fields=["name", "full_name", "mobile_no", "email_id", "designation", "is_primary_contact"],
		)
	}
	customer = customer_of_deal(deal)
	others = deal_capture.contacts(customer) if customer else []
	return [on_deal[name] for name in names if name in on_deal] + [
		row for row in others if row["name"] not in on_deal
	]


def _person(deal, person: dict) -> tuple[str, str | None]:
	"""The Contact for a typed person, and its name when it was saved before."""
	from crm.fcrm.doctype.crm_deal.crm_deal import create_contact

	data = create._fields(person, PERSON)
	if not data.first_name:
		frappe.throw(_("Type the person's name."))
	data.mobile_no = clean_mobile(data.mobile_no)
	if data.email:
		data.email = check_email(data.email)
	saved = _with_number_or_email(data.mobile_no, data.email)
	if saved:
		offered = [row["name"] for row in _contacts(deal)]
		name = next((name for name in saved if name in offered), None) or next(
			(name for name in saved if frappe.has_permission("Contact", "read", name)), None
		)
		if not name:
			frappe.throw(_("This number or email is saved for a contact you can't open. Ask your manager."))
		return name, frappe.db.get_value("Contact", name, "full_name") or name
	name = create_contact({**data, "organization": deal.organization})
	if data.designation:
		deal_capture._set_designation(name, data.designation)
	return name, None


def _with_number_or_email(mobile_no: str, email: str) -> list[str]:
	"""Contacts with this number, however it was typed, then those with this email."""
	phone = mobile_pattern(mobile_no)
	found = frappe.get_all(
		"Contact Phone",
		filters={"parenttype": "Contact", "phone": ["like", phone] if phone else mobile_no},
		pluck="parent",
	)
	if email:
		found += frappe.get_all(
			"Contact Email", filters={"parenttype": "Contact", "email_id": email}, pluck="parent"
		)
	return list(dict.fromkeys(found))
