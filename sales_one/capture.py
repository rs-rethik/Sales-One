"""The Sales One lead capture form: one form for walk-ins, field visits, event stalls and meetings.

Saving finds who the person is by mobile number (an open lead, an open deal, or a contact of a known
organisation; otherwise a new lead), adds the products they looked at, opens one follow-up task per
kind of want and the dated next action, writes a note, and keeps the whole meeting as a Sales Capture.
Everything is written with the salesperson's own CRM permissions, in one transaction.
"""

import frappe
from frappe import _
from frappe.utils import add_days, escape_html, flt, get_datetime, getdate, nowdate

from sales_one import gstin as lead_gstin
from sales_one import closing_date, lead_origin, scope
from sales_one import places as lead_places
from sales_one.activity import DEAL, LEAD
from sales_one.email_check import check_email
from sales_one.phone import check_mobile

PLACE_TYPES = ("Walk-in", "Field Visit", "Event", "Meeting")
TEMPERATURES = ("Hot", "Warm", "Cold")
# Pranera's own mandatory Lead Temperature, a Custom Field from before CRM had one; the older
# leads and the visitor app use it, so a new lead gets the value in both
CUSTOM_TEMPERATURE = "custom_lead_temperature"
NEXT_ACTIONS = ("Call", "Mail", "Visit")
WANTS = ("Price", "Swatch", "Bulk Enquiry", "Confirmed Order")
OPEN_TYPES = ("Open", "Ongoing", "On Hold")
MAX_ITEMS = 30
TASK_TIME = "10:00:00"
# Walk-ins and event stalls have CRM lead sources already; visits and meetings come from Settings.
SOURCES = {"Walk-in": "Walk In", "Event": "Exhibition"}
# a lead's Job Title when none was typed, so the field is never left blank
NO_JOB_TITLE = "N/A"
# CRM Product's link to its ERPNext Item, where CRM's ERPNext Item sync is installed
ERPNEXT_ITEM_FIELD = "erpnext_item_code"


def places() -> dict:
	settings = frappe.get_cached_doc("Sales One Settings")
	today = getdate(nowdate())
	events = frappe.get_all(
		"Sales Event",
		filters={"is_active": 1, "to_date": [">=", add_days(today, -1)]},
		fields=["name", "city", "from_date", "to_date"],
		order_by="from_date asc",
	)
	return {
		"place_types": PLACE_TYPES,
		"locations": [row.location for row in settings.walk_in_locations],
		"events": events,
		# a known contact's number opens a deal
		"needs_closing_date": closing_date.needed(),
	}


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


def save(values: dict, client_id: str) -> dict:
	user = frappe.session.user
	done = frappe.db.get_value("Sales Capture", {"client_id": client_id, "user": user}, "name")
	if done:  # a retry of a save that already reached the server
		return result(done)

	data = _clean(values)
	found = match(data.mobile_no)
	record, matched_by = _record_for(found, data)
	# Someone else's lead or deal the salesperson may not edit: its owner gets the tasks and the note
	# (the CRM document's duplicate rule: "the lead owner is told"); the record itself stays as it is.
	editable = bool(record.is_new()) or scope.can(record.doctype, record.name, "write")
	assignee = frappe.session.user if editable else (_owner(record) or frappe.session.user)
	names = item_names(data["items"])
	if editable:
		_add_products(record, data["items"], names)
	tasks = _want_tasks(record, data["items"], names, assignee, editable)
	tasks.append(_next_action_task(record, data, assignee, editable))
	_note(record, data, names, editable)
	if data.card_photo:
		attach_own_file(data.card_photo, record.doctype, record.name)

	capture = frappe.get_doc(
		{
			"doctype": "Sales Capture",
			**{key: data[key] for key in _CAPTURE_FIELDS},
			"contact_name": data.contact_name or _title(record),
			"lead": record.name if record.doctype == LEAD else None,
			"deal": record.name if record.doctype == DEAL else None,
			"matched_by": matched_by,
			"tasks": ", ".join(str(t.name) for t in tasks),
			"client_id": client_id,
			"items": data["items"],
		}
	).insert()
	return result(capture.name)


def result(capture_name: str) -> dict:
	capture = frappe.get_doc("Sales Capture", capture_name)
	capture.check_permission("read")
	doctype, name = (DEAL, capture.deal) if capture.deal else (LEAD, capture.lead)
	task_names = [t.strip() for t in (capture.tasks or "").split(",") if t.strip()]
	owner = frappe.db.get_value(doctype, name, "deal_owner" if doctype == DEAL else "lead_owner")
	return {
		"capture": capture.name,
		"record": {"doctype": doctype, "name": name, "title": capture.contact_name},
		"owner_name": frappe.utils.get_fullname(owner) if owner and owner != capture.user else None,
		"matched_by": capture.matched_by,
		# the tasks this capture opened (some may be on another owner's record)
		"tasks": frappe.get_all(
			"CRM Task",
			filters={"name": ["in", task_names or [""]]},
			fields=["name", "title", "due_date", "priority", "assigned_to"],
			order_by="due_date asc",
		),
		"won": bool(
			capture.deal and _status_type(DEAL, frappe.db.get_value(DEAL, capture.deal, "status")) == "Won"
		),
	}


# --- input -----------------------------------------------------------------------------------------

_CAPTURE_FIELDS = (
	"place_type",
	"place",
	"sales_event",
	"latitude",
	"longitude",
	"mobile_no",
	"designation",
	"email",
	"company_name",
	"city",
	"gstin",
	"address",
	"card_photo",
	"temperature",
	"notes",
	"next_action",
	"next_action_date",
)


def _clean(values: dict) -> frappe._dict:
	"""Only the fields the form sends, checked one by one (never the whole dict onto a document)."""
	if not isinstance(values, dict):
		frappe.throw(_("The capture didn't arrive whole. Try saving again."))
	text = {key: _text(values.get(key)) for key in (*_CAPTURE_FIELDS, "contact_name", "state")}
	data = frappe._dict(text)
	data.latitude, data.longitude = _number(values.get("latitude")), _number(values.get("longitude"))
	_check_place(data)
	data.mobile_no = clean_mobile(data.mobile_no)
	data.gstin = lead_gstin.clean(data.gstin)
	data.email = check_email(data.email)
	_check_choice(data.temperature, TEMPERATURES, _("Hot, Warm or Cold"))
	_check_choice(data.next_action, NEXT_ACTIONS, _("the next action: Call, Mail or Visit"))
	if not data.next_action_date:
		frappe.throw(_("Pick the date for the next action ({0}).").format(_(data.next_action)))
	if getdate(data.next_action_date) < getdate(nowdate()):
		frappe.throw(
			_("The next action can't be in the past ({0}). Pick today or a later day.").format(
				frappe.format(data.next_action_date, "Date")
			)
		)
	data["items"] = _items(values.get("items"))
	data.expected_closure_date = _text(values.get("expected_closure_date"))
	return data


def _check_place(data):
	_check_choice(data.place_type, PLACE_TYPES, _("where you are: Walk-in, Field Visit, Event or Meeting"))
	if data.place_type == "Walk-in":
		locations = [row.location for row in frappe.get_cached_doc("Sales One Settings").walk_in_locations]
		if data.place not in locations:
			frappe.throw(
				_("Pick the walk-in location: {0}.").format(", ".join(locations) or _("none set up"))
			)
	if data.place_type == "Event":
		if not (data.sales_event and frappe.db.get_value("Sales Event", data.sales_event, "is_active")):
			frappe.throw(_("Pick the event you are at."))
		data.place = data.sales_event
	else:
		data.sales_event = None


def _items(rows) -> list[dict]:
	if rows in (None, ""):
		return []
	if not isinstance(rows, list) or len(rows) > MAX_ITEMS:
		frappe.throw(_("Add up to {0} products to one capture.").format(MAX_ITEMS))
	items = []
	for idx, row in enumerate(rows, start=1):
		row = row if isinstance(row, dict) else {}
		code = _text(row.get("item_code"))
		if not code or not frappe.db.exists("Item", {"name": code, "disabled": 0}):
			frappe.throw(_("Product {0}: item {1} wasn't found.").format(idx, code or "—"))
		want = _text(row.get("want"))
		_check_choice(
			want,
			WANTS,
			_("what they want for {0}: Price, Swatch, Bulk Enquiry or Confirmed Order").format(code),
		)
		if want in ("Bulk Enquiry", "Confirmed Order") and not row.get("required_date"):
			frappe.throw(_("Product {0} ({1}): add the date they need it by.").format(idx, code))
		items.append(
			{
				"item_code": code,
				"colour": _text(row.get("colour")),
				"qty": max(_number(row.get("qty")) or 0, 0),
				"uom": _text(row.get("uom")) or frappe.db.get_value("Item", code, "stock_uom"),
				"want": want,
				"required_date": _text(row.get("required_date")) or None,
			}
		)
	return items


def _check_choice(value, choices, what: str):
	if value not in choices:
		frappe.throw(_("Choose {0}.").format(what))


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


def _text(value) -> str:
	return str(value).strip()[:500] if value not in (None, "") else ""


def _number(value) -> float | None:
	try:
		return float(value) if value not in (None, "") else None
	except (TypeError, ValueError):
		return None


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


def _owner(record) -> str | None:
	return record.get("lead_owner" if record.doctype == LEAD else "deal_owner")


def _record_for(found: dict, data) -> tuple:
	if found["kind"] in ("lead", "deal"):
		return frappe.get_doc(found["doctype"], found["name"]), found["kind"]
	if found["kind"] == "contact":
		return _new_deal(found, data), "contact"
	return _new_lead(data), "new"


def _new_lead(data):
	if not data.contact_name:
		frappe.throw(_("Type the person's name."))
	if not data.city:
		frappe.throw(_("Type the city, so the lead reaches the right territory."))
	lead = frappe.new_doc(LEAD)
	lead.update(
		{
			"first_name": data.contact_name,
			"organization": data.company_name,
			"mobile_no": data.mobile_no,
			"email": data.email,
			"job_title": data.designation or NO_JOB_TITLE,
			"source": _source(data.place_type),
		}
	)
	# the Hot, Warm or Cold asked on Capture, on the lead too
	set_temperature(lead, data.temperature)
	lead_places.place_new_lead(lead, data.state, data.city)
	if lead.meta.has_field("custom_temp_organization"):
		lead.custom_temp_organization = data.company_name  # the visitor app's temporary organisation
	lead_gstin.set_on(lead, data.gstin)
	lead_origin.set_on(lead, {"latitude": data.latitude, "longitude": data.longitude})
	lead.insert()
	return lead


def _new_deal(found: dict, data):
	closing = closing_date.check(data.expected_closure_date)
	deal = frappe.new_doc(DEAL)
	deal.update(
		{
			"organization": found["organization"],
			"deal_owner": frappe.session.user,
			"source": _source(data.place_type),
			"mobile_no": data.mobile_no,
			"email": data.email,
			"expected_closure_date": closing,
		}
	)
	deal.append("contacts", {"contact": found["contact"], "is_primary": 1})
	deal.insert()
	return deal


def _source(place_type: str) -> str | None:
	settings = frappe.get_cached_doc("Sales One Settings")
	source = SOURCES.get(place_type) or {
		"Field Visit": settings.visit_source,
		"Meeting": settings.meeting_source,
	}.get(place_type)
	return source if source and frappe.db.exists("CRM Lead Source", source) else None


def _title(record) -> str:
	if record.doctype == LEAD:
		return record.lead_name or record.organization or record.name
	return record.organization or record.lead_name or record.name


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


def _add_products(record, items: list[dict], names: dict):
	"""Products on the lead or deal, and the status a want moves it to."""
	add_products(record, items, names)
	if record.doctype == LEAD and any(r["want"] == "Bulk Enquiry" for r in items):
		status = frappe.get_cached_doc("Sales One Settings").requirement_status
		if status:
			record.status = status
	if record.doctype == DEAL and any(r["want"] == "Confirmed Order" for r in items):
		won = frappe.get_all(
			"CRM Deal Status", filters={"type": "Won"}, pluck="name", order_by="position asc", limit=1
		)
		if won:
			record.status = won[0]
	scope.save(record)


def add_products(record, items: list[dict], names: dict):
	"""ERPNext items on the lead's or deal's own product list (CRM Products), with the amounts and totals
	CRM's own form would show, before tax. The rate is the one the salesperson typed (the lead form),
	else the list rate (Capture)."""
	from sales_one.crm_lines import item_values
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
				**item_values(row["item_code"], name),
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


def _want_tasks(record, items: list[dict], names: dict, assignee: str, editable: bool) -> list:
	tasks = []
	tomorrow = add_days(getdate(nowdate()), 1)
	for want in WANTS:
		rows = [r for r in items if r["want"] == want]
		if not rows:
			continue
		listed = ", ".join(_line(r, names) for r in rows)
		if want == "Price":
			title, due, priority = _("Send quotation: {0}").format(listed), tomorrow, "Medium"
		elif want == "Swatch":
			title, due, priority = _("Send swatches: {0}").format(listed), tomorrow, "Medium"
		elif want == "Bulk Enquiry":
			title, due, priority = _("Quote bulk enquiry: {0}").format(listed), tomorrow, "High"
		elif record.doctype == DEAL and editable:
			title, due, priority = _("Book order: {0}").format(listed), getdate(nowdate()), "High"
		else:
			title = _("Confirmed order: convert the lead and book the order: {0}").format(listed)
			due, priority = getdate(nowdate()), "High"
		tasks.append(_task(record, title, due, priority, assignee, editable))
	return tasks


def _line(row: dict, names: dict) -> str:
	parts = [names.get(row["item_code"], row["item_code"])]
	if row["colour"]:
		parts.append(row["colour"])
	if row["qty"]:
		parts.append(f"{row['qty']:g} {row['uom'] or ''}".strip())
	if row["required_date"]:
		parts.append(_("by {0}").format(frappe.format(row["required_date"], "Date")))
	return " ".join(parts)


def _next_action_task(record, data, assignee: str, editable: bool):
	title = _("{0}: {1}").format(_(data.next_action), data.contact_name or _title(record))
	return _task(record, title, getdate(data.next_action_date), "Medium", assignee, editable)


def _task(record, title: str, due, priority: str, assignee: str, editable: bool):
	task = frappe.get_doc(
		{
			"doctype": "CRM Task",
			"title": title[:140],
			"description": escape_html(title),
			"assigned_to": assignee,
			"status": "Todo",
			"priority": priority,
			"due_date": get_datetime(f"{due} {TASK_TIME}"),
			"reference_doctype": record.doctype,
			"reference_docname": record.name,
		}
	)
	# On someone else's record the salesperson informs its owner: the task is the system's message.
	return task.insert(ignore_permissions=not editable)


def _note(record, data, names: dict, editable: bool):
	where = data.place or data.place_type
	lines = [
		_("{0} at {1}").format(_(data.place_type), where),
		_("Temperature: {0}").format(_(data.temperature)),
	]
	if data.company_name or data.designation:
		lines.append(" · ".join(part for part in (data.designation, data.company_name) if part))
	for row in data["items"]:
		lines.append(f"• {_line(row, names)} — {_(row['want'])}")
	if data.notes:
		lines.append(data.notes)
	frappe.get_doc(
		{
			"doctype": "FCRM Note",
			"title": _("{0} capture").format(_(data.place_type)),
			"content": "<br>".join(escape_html(line) for line in lines),
			"reference_doctype": record.doctype,
			"reference_docname": record.name,
		}
	).insert(ignore_permissions=not editable)  # see _task


def attach_own_file(file_url: str, doctype: str, name: str):
	"""Attach an upload (a card photo, a bill) to a record; it must be the salesperson's own upload."""
	file_name = frappe.db.get_value("File", {"file_url": file_url, "owner": frappe.session.user}, "name")
	if not file_name:
		frappe.throw(_("That photo wasn't found among your uploads. Take the photo again."))
	file = frappe.get_doc("File", file_name)
	file.attached_to_doctype, file.attached_to_name = doctype, name
	file.save()


def _status_type(doctype: str, status: str | None) -> str | None:
	return frappe.get_cached_value(f"{doctype} Status", status, "type") if status else None
