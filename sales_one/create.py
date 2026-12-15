"""The lead a salesperson creates from Sales One's lead form.

It is written with the salesperson's own permissions and only from the fields listed here (never
the whole form onto a document). A mobile number that already belongs to an open deal, or to a contact
of a known organisation, creates nothing: the form gets that record back (the CRM document's duplicate
rule, M7). A number on an open lead does not stop a new lead (the client's choice, December 2026); the
form shows the open lead as a warning.
"""

import frappe
from frappe import _
from frappe.utils import flt

from sales_one import card_reader, places, scope
from sales_one import gstin as lead_gstin
from sales_one.activity import LEAD
from sales_one.capture import (
	NO_JOB_TITLE,
	TEMPERATURES,
	add_products,
	attach_own_file,
	clean_mobile,
	item_names,
	match,
	mobile_pattern,
	set_temperature,
	shown,
)
from sales_one.email_check import check_email

MAX_LINES = 50
MAX_CARD_PHOTOS = 2  # a visiting card's front and back
# a lead met at an exhibition: CRM's source and the custom field that names the event
EVENT_SOURCE = "Exhibition/Event"
EVENT_FIELD = "custom_event_name"
EVENT_NAME_LENGTH = 140
MAX_CUSTOMERS = 5


def options() -> dict:
	"""The choices the lead form offers: lead sources, card reading, states and cities, the event."""
	return {
		"sources": frappe.get_all("CRM Lead Source", pluck="name", order_by="name asc"),
		# the lead form's Scan visiting card (card_reader.py, Sales One's own AI key)
		"can_read_cards": card_reader.available(),
		# the lead form's State and City lists (places.py)
		"places": places.options(),
		# the event name a lead with the source Exhibition/Event starts with
		"event": {
			"source": EVENT_SOURCE,
			"name": frappe.db.get_single_value("Sales One Settings", "event_name") or "",
		}
		if frappe.get_meta(LEAD).has_field(EVENT_FIELD)
		else None,
	}


def lookup(mobile: str) -> dict:
	"""What the CRM and ERPNext know about a mobile number while the lead form is being filled.

	existing: an open lead or deal (or a contact of a CRM organisation) that already has the number,
	as on saving. customers: ERPNext customers with the number (on the customer or on one of its
	contacts) that the user may read, with the details the form can fill in.
	"""
	pattern = mobile_pattern(mobile)
	if not pattern:
		return {"existing": None, "customers": []}
	return {"existing": shown(_existing(mobile)), "customers": _customers_with(pattern)}


def _customers_with(pattern: str) -> list[dict]:
	# a contact's numbers live in its phone rows; mobile_no only copies the primary one
	contacts = frappe.get_all(
		"Contact Phone", filters={"parenttype": "Contact", "phone": ["like", pattern]}, pluck="parent"
	)
	contact_of = {}
	if contacts:
		for link in frappe.get_all(
			"Dynamic Link",
			filters={"parenttype": "Contact", "parent": ["in", contacts], "link_doctype": "Customer"},
			fields=["parent", "link_name"],
		):
			contact_of.setdefault(link.link_name, link.parent)
	direct = frappe.get_all("Customer", filters={"mobile_no": ["like", pattern]}, pluck="name")
	names = list({*contact_of, *direct})
	if not names:
		return []
	customers = frappe.get_list(
		"Customer",
		filters={"name": ["in", names], "disabled": 0},
		fields=["name", "customer_name", "email_id", "customer_primary_contact", "customer_primary_address"],
		order_by="modified desc",
		limit_page_length=MAX_CUSTOMERS,
	)
	people = _contacts([contact_of.get(c.name) or c.customer_primary_contact for c in customers])
	cities = _cities([c.customer_primary_address for c in customers])
	rows = []
	for customer in customers:
		person = people.get(contact_of.get(customer.name) or customer.customer_primary_contact) or {}
		rows.append(
			{
				"customer": customer.name,
				"organization": customer.customer_name,
				"first_name": person.get("name") or "",
				"email": person.get("email_id") or customer.email_id or "",
				"city": cities.get(customer.customer_primary_address) or "",
			}
		)
	return rows


def _contacts(names: list[str | None]) -> dict:
	names = [n for n in names if n]
	if not names or not frappe.has_permission("Contact", "read"):
		return {}
	rows = frappe.get_list(
		"Contact",
		filters={"name": ["in", names]},
		fields=["name", "first_name", "last_name", "email_id"],
	)
	return {
		row.name: {
			"name": " ".join(p for p in (row.first_name, row.last_name) if p),
			"email_id": row.email_id,
		}
		for row in rows
	}


def _cities(addresses: list[str | None]) -> dict:
	addresses = [a for a in addresses if a]
	if not addresses or not frappe.has_permission("Address", "read"):
		return {}
	return dict(
		frappe.get_list("Address", filters={"name": ["in", addresses]}, fields=["name", "city"], as_list=True)
	)


def lead(values: dict) -> dict:
	data = _fields(
		values,
		(
			"first_name",
			"job_title",
			"organization",
			"mobile_no",
			"email",
			"state",
			"city",
			"source",
			"gstin",
			"lead_temperature",
		),
	)
	data.mobile_no = clean_mobile(data.mobile_no)
	data.gstin = lead_gstin.clean(data.gstin)
	data.email = check_email(data.email)
	if not data.first_name:
		frappe.throw(_("Type the person's name."))
	# how warm the lead is: CRM Lead's own Lead Temperature, which Sales One asks for every lead
	if data.lead_temperature not in TEMPERATURES:
		frappe.throw(_("Pick the lead temperature: Hot, Warm or Cold."))
	items = checked_products(values.get("items"))
	card_photos = _card_photos(values.get("card_photos"))
	existing = _existing(data.mobile_no)
	if existing and existing["kind"] != "lead":
		return {"existing": shown(existing)}
	names = item_names(items)
	for index, row in enumerate(items, start=1):
		if row["item_code"] not in names:
			frappe.throw(_("Product {0}: item {1} wasn't found.").format(index, row["item_code"]))
	doc = frappe.new_doc(LEAD)
	doc.update(
		{
			"first_name": data.first_name,
			"job_title": data.job_title or NO_JOB_TITLE,
			"organization": data.organization,
			"mobile_no": data.mobile_no,
			"email": data.email,
			"source": _source(data.source),
		}
	)
	set_temperature(doc, data.lead_temperature)
	_set_event(doc)
	places.place_new_lead(doc, data.state, data.city)
	lead_gstin.set_on(doc, data.gstin)
	add_products(doc, items, names)
	doc.insert()
	# the visiting card, front and back, kept on the lead for reference
	for file_url in card_photos:
		attach_own_file(file_url, LEAD, doc.name)
	return {
		"doctype": LEAD,
		"name": doc.name,
		# given by the territory to someone else: the maker may not reach it (scope.py)
		"owner_name": frappe.utils.get_fullname(doc.lead_owner),
		"can_open": scope.can(LEAD, doc.name, "read"),
	}


def _card_photos(urls) -> list[str]:
	"""The visiting card photos sent with a lead: at most the front and the back, as file URLs."""
	if not urls:
		return []
	if not isinstance(urls, list) or len(urls) > MAX_CARD_PHOTOS:
		frappe.throw(
			_("Send at most {0} visiting card photos: the front and the back.").format(MAX_CARD_PHOTOS)
		)
	if not all(isinstance(url, str) and url for url in urls):
		frappe.throw(_("A visiting card photo didn't arrive whole. Take it again."))
	return list(dict.fromkeys(urls))


def checked_products(rows) -> list[dict]:
	"""The products the person is interested in: an item, a quantity (0 when not known) and the rate
	the salesperson quoted, before tax, which every product needs."""
	if rows in (None, ""):
		return []
	if not isinstance(rows, list) or len(rows) > MAX_LINES:
		frappe.throw(_("Add up to {0} products.").format(MAX_LINES))
	items = []
	for index, row in enumerate(rows, start=1):
		code = str(row.get("item_code") or "").strip() if isinstance(row, dict) else ""
		if not code:
			frappe.throw(_("Product {0} has no item.").format(index))
		qty = flt(row.get("qty"))
		if qty < 0:
			frappe.throw(_("Product {0} ({1}): the quantity can't be below zero.").format(index, code))
		if row.get("rate") in (None, ""):
			frappe.throw(_("Product {0} ({1}): type the rate.").format(index, code))
		rate = flt(row.get("rate"))
		if rate < 0:
			frappe.throw(_("Product {0} ({1}): the rate can't be below zero.").format(index, code))
		items.append({"item_code": code, "qty": qty, "rate": rate})
	return items


def _existing(mobile_no: str) -> dict | None:
	found = match(mobile_no)
	return None if found["kind"] == "new" else found


def _set_event(doc):
	"""A lead met at an exhibition names the event set in Sales One Settings. The form shows it locked:
	for now the office names the event, not the Sales Person."""
	if doc.source != EVENT_SOURCE or not doc.meta.has_field(EVENT_FIELD):
		return
	name = frappe.db.get_single_value("Sales One Settings", "event_name") or ""
	doc.set(EVENT_FIELD, name[:EVENT_NAME_LENGTH])


def _source(source: str | None) -> str | None:
	if not source:
		return None
	if not frappe.db.exists("CRM Lead Source", source):
		frappe.throw(_("The lead source {0} doesn't exist. Pick one from the list.").format(source))
	return source


def _fields(values, keys: tuple[str, ...]) -> frappe._dict:
	"""Only the listed fields, as trimmed text."""
	if not isinstance(values, dict):
		frappe.throw(_("The form didn't arrive whole. Try again."))
	return frappe._dict(
		{key: str(values[key]).strip()[:500] if values.get(key) not in (None, "") else "" for key in keys}
	)
