"""What a salesperson creates from Sales One's create sheet (the plus button): a lead, a deal, a
quotation, a follow-up and an expense claim.

Each one is written with the salesperson's own permissions and only from the fields listed here (never
the whole form onto a document). A mobile number that already belongs to an open lead or deal, or to a
contact of a known organisation, creates nothing: the form gets that record back, so one person never
gets two records (the CRM document's duplicate rule, M7).
"""

import frappe
from frappe import _
from frappe.utils import escape_html, flt, get_datetime, getdate, nowdate

from sales_one import card_reader, deal_form, places, scope
from sales_one import gstin as lead_gstin
from sales_one.activity import DEAL, LEAD
from sales_one.capture import (
	NO_JOB_TITLE,
	TASK_TIME,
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
from sales_one.customer_setup import customer_of_deal
from sales_one.documents import QUOTATION, SALES_ORDER, deal_field
from sales_one.email_check import check_email

MAX_LINES = 50
MAX_CARD_PHOTOS = 2  # a visiting card's front and back
# a lead met at an exhibition: CRM's source and the custom field that names the event
EVENT_SOURCE = "Exhibition/Event"
EVENT_FIELD = "custom_event_name"
EVENT_NAME_LENGTH = 140
MAX_CUSTOMERS = 5


def default_company() -> str | None:
	"""The user's default company; else the only company their User Permissions allow; else the site's.

	frappe.defaults.get_user_default gives nothing when the site's default company is one the user
	isn't allowed, so a salesperson limited to one company gets that one.
	"""
	company = frappe.defaults.get_user_default("Company")
	if company:
		return company
	allowed = frappe.get_list("Company", pluck="name", limit_page_length=2)
	if len(allowed) == 1:
		return allowed[0]
	return frappe.db.get_single_value("Global Defaults", "default_company") if allowed else None


def options() -> dict:
	"""The choices the forms offer: lead sources, expense types, and whether the user can claim expenses."""
	return {
		"sources": frappe.get_all("CRM Lead Source", pluck="name", order_by="name asc"),
		"expense_types": frappe.get_list("Expense Claim Type", pluck="name", order_by="name asc")
		if _has_hrms() and frappe.has_permission("Expense Claim Type", "read")
		else [],
		"has_employee": bool(_employee(throw=False)) if _has_hrms() else False,
		# the lead form's Scan visiting card (card_reader.py, Sales One's own AI key)
		"can_read_cards": card_reader.available(),
		# the lead form's State and City lists (places.py)
		"places": places.options(),
		# the deal form's Existing customer (deal_form.py)
		"can_pick_customer": deal_form.can_pick_customer(),
		# the event name a lead with the source Exhibition/Event starts with
		"event": {
			"source": EVENT_SOURCE,
			"name": frappe.db.get_single_value("Sales One Settings", "event_name") or "",
		}
		if frappe.get_meta(LEAD).has_field(EVENT_FIELD)
		else None,
	}


ORGANIZATION = "CRM Organization"
# what the deal form shows of an organisation, and asks for a new one (CRM's own create_organization)
ORGANIZATION_FIELDS = ("website", "industry", "territory", "no_of_employees", "annual_revenue")
CONTACT_FIELDS = ["name", "full_name", "mobile_no", "email_id", "designation", "company_name"]
MAX_CONTACTS = 8


def deal_options() -> dict:
	"""The choices the deal form offers for a new organisation."""
	return {
		"industries": frappe.get_all("CRM Industry", pluck="name", order_by="name asc"),
		"territories": frappe.get_all(
			"CRM Territory", filters={"is_group": 0}, pluck="name", order_by="name asc"
		),
		"employee_ranges": _employee_ranges(),
	}


def _employee_ranges() -> list[str]:
	field = frappe.get_meta(ORGANIZATION).get_field("no_of_employees")
	return [o for o in (field.options or "").split("\n") if o] if field else []


def organization_details(name: str) -> dict:
	"""An organisation the rep picked on the deal form: its details and the people saved for it."""
	org = frappe.get_doc(ORGANIZATION, name)
	org.check_permission("read")
	return {
		"name": org.name,
		"title": org.organization_name or org.name,
		**{field: org.get(field) for field in ORGANIZATION_FIELDS},
		"currency": org.currency,
		"city": frappe.db.get_value("Address", org.address, "city") if org.address else None,
		"contacts": contacts(None, org.name),
	}


def contacts(text: str | None, organization: str | None) -> list[dict]:
	"""Contacts by name, mobile or email (the organisation's own first); with no text, the
	organisation's contacts."""
	text = (text or "").strip()
	if not text:
		if not organization or not frappe.has_permission("Contact", "read"):
			return []
		return _with_organization(
			frappe.get_list(
				"Contact",
				filters={"company_name": organization},
				fields=CONTACT_FIELDS,
				order_by="modified desc",
				limit_page_length=MAX_CONTACTS,
			)
		)
	digits = "".join(c for c in text if c.isdigit())
	if len(digits) >= 4 and not any(c.isalpha() for c in text):
		# part of a number, saved as typed ("+91 98430 12345"): the digits with anything between them;
		# a contact's numbers live in its phone rows, mobile_no only copies the primary one
		pattern = "%" + "%".join(digits[-10:]) + "%"
		names = frappe.get_all(
			"Contact Phone", filters={"parenttype": "Contact", "phone": ["like", pattern]}, pluck="parent"
		)
		if not names:
			return []
		filters, or_filters = {"name": ["in", names]}, None
	else:
		like = f"%{text}%"
		filters, or_filters = None, {"full_name": ["like", like], "email_id": ["like", like]}
	rows = frappe.get_list(
		"Contact",
		filters=filters,
		or_filters=or_filters,
		fields=CONTACT_FIELDS,
		order_by="modified desc",
		limit_page_length=MAX_CONTACTS,
	)
	rows.sort(key=lambda row: row.company_name != organization)
	return _with_organization(rows)


def _with_organization(rows: list[dict]) -> list[dict]:
	"""``organization``: the CRM Organization a contact works at (its company_name), when there is one."""
	names = {row.company_name for row in rows if row.company_name}
	known = (
		set(frappe.get_all(ORGANIZATION, filters={"name": ["in", list(names)]}, pluck="name"))
		if names
		else set()
	)
	for row in rows:
		row["organization"] = row.company_name if row.company_name in known else None
	return rows


def organizations(text: str | None) -> list[dict]:
	filters = {"organization_name": ["like", f"%{text.strip()}%"]} if text and text.strip() else {}
	return frappe.get_list(
		"CRM Organization",
		filters=filters,
		fields=["name", "organization_name", "territory"],
		order_by="modified desc",
		limit_page_length=8,
	)


# --- lead and deal ---------------------------------------------------------------------------------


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
	if existing:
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


def deal(values: dict) -> dict:
	from crm.fcrm.doctype.crm_deal.crm_deal import create_deal

	data = _fields(
		values,
		(
			"organization",
			"organization_name",
			"contact",
			"first_name",
			"last_name",
			"mobile_no",
			"email",
			"expected_deal_value",
			"expected_closure_date",
			"source",
			"customer",
			*ORGANIZATION_FIELDS,
		),
	)
	lines = deal_form.products(checked_products(values.get("items")))
	customer = deal_form.customer(data.customer)
	if data.expected_closure_date and getdate(data.expected_closure_date) < getdate(nowdate()):
		frappe.throw(
			_("The expected closing date can't be in the past ({0}).").format(
				frappe.format(data.expected_closure_date, "Date")
			)
		)
	value = flt(data.expected_deal_value)
	if value < 0:
		frappe.throw(_("The expected value can't be below zero ({0}).").format(value))
	if data.organization:
		frappe.get_doc(ORGANIZATION, data.organization).check_permission("read")
		new_organization = {}
	elif data.organization_name:
		new_organization = _new_organization(data)
	else:
		frappe.throw(_("Pick the organisation, or type the name of a new one."))
	contact = None
	if data.contact:
		frappe.get_doc("Contact", data.contact).check_permission("read")
		contact = data.contact
	elif not (data.first_name or data.mobile_no):
		frappe.throw(_("Pick the contact, or type the name of a new one."))
	if data.email and not contact:
		data.email = check_email(data.email)
	if data.mobile_no and not contact:
		data.mobile_no = clean_mobile(data.mobile_no)
		existing = _existing(data.mobile_no)
		# a contact of the organisation the deal is for becomes the deal's contact
		if existing and existing["kind"] == "contact" and existing["organization"] == data.organization:
			contact = existing["contact"]
		elif existing:
			return {"existing": shown(existing)}
	name = create_deal(
		{
			"organization": data.organization or None,
			"organization_name": None if data.organization else data.organization_name,
			**new_organization,
			"contact": contact,
			"first_name": None if contact else data.first_name or None,
			"last_name": None if contact else data.last_name or None,
			"mobile_no": None if contact else data.mobile_no or None,
			"email": None if contact else data.email or None,
			"expected_deal_value": deal_form.expected_value(value, lines) or None,
			"expected_closure_date": data.expected_closure_date or None,
			"status": _first_status(DEAL),
			"deal_owner": frappe.session.user,
			"source": _source(data.source),
			**lines,
			**customer,
		}
	)
	deal_form.finish(name, data.customer)
	return {"doctype": DEAL, "name": name}


def _new_organization(data) -> dict:
	"""The details of a new organisation, checked against CRM's own lists."""
	for field, doctype in (("industry", "CRM Industry"), ("territory", "CRM Territory")):
		if data[field] and not frappe.db.exists(doctype, data[field]):
			frappe.throw(_("{0} isn't in the list of {1}. Pick one from it.").format(data[field], _(doctype)))
	if data.no_of_employees and data.no_of_employees not in _employee_ranges():
		frappe.throw(_("Pick the number of employees from the list, not {0}.").format(data.no_of_employees))
	revenue = flt(data.annual_revenue)
	if revenue < 0:
		frappe.throw(_("The annual revenue can't be below zero ({0}).").format(revenue))
	return {
		"website": data.website or None,
		"industry": data.industry or None,
		"territory": data.territory or None,
		"no_of_employees": data.no_of_employees or None,
		"annual_revenue": revenue or None,
	}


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


def _first_status(doctype: str) -> str | None:
	statuses = frappe.get_all(
		f"{doctype} Status", filters={"type": "Open"}, pluck="name", order_by="position asc", limit=1
	)
	return statuses[0] if statuses else None


# --- quotation -------------------------------------------------------------------------------------


def quotation(values: dict) -> dict:
	"""Make and submit an ERPNext Quotation for a customer (or the customer of the deal it came from)."""
	if not isinstance(values, dict):
		frappe.throw(_("The quotation didn't arrive whole. Try again."))
	party = values.get("party")
	customer = _customer_of(party)
	valid_till = _future_date(values.get("valid_till"), _("Valid till"))
	doc = _selling_doc(
		QUOTATION,
		{"quotation_to": "Customer", "party_name": customer, "order_type": "Sales", "valid_till": valid_till},
		_lines(values.get("items")),
	)
	_link_deal(doc, _deal_of(party))
	doc.insert()
	doc.submit()
	return {"doctype": QUOTATION, "name": doc.name}


def sales_order(values: dict) -> dict:
	"""Make an ERPNext Sales Order for a customer (or the customer of the deal it came from), or against
	a submitted quotation (``quotation``): saved as a draft for the office to check, or submitted at
	once when ``submit`` is set."""
	if not isinstance(values, dict):
		frappe.throw(_("The order didn't arrive whole. Try again."))
	delivery = _future_date(values.get("delivery_date"), _("Delivery date"))
	if not delivery:
		frappe.throw(_("Pick the delivery date."))
	if values.get("quotation"):
		doc = _order_from_quotation(str(values["quotation"]), values.get("items"), delivery)
	else:
		party = values.get("party")
		customer = _customer_of(party)
		lines = _lines(values.get("items"))
		for line in lines:
			line["delivery_date"] = delivery
		doc = _selling_doc(
			SALES_ORDER,
			{"customer": customer, "order_type": "Sales", "delivery_date": delivery},
			lines,
		)
		_link_deal(doc, _deal_of(party))
	doc.insert()
	if values.get("submit"):
		doc.check_permission("submit")
		doc.submit()
	return {"doctype": SALES_ORDER, "name": doc.name, "docstatus": doc.docstatus}


def _order_from_quotation(quotation: str, rows, delivery):
	"""ERPNext's own Quotation → Sales Order mapping, so each order line points to its quotation line
	and the quotation's status follows. The quoted rates stay; the rep picks how much of each line to
	order now (up to what is left), and the order links to the quotation's deal."""
	from erpnext.selling.doctype.quotation.quotation import make_sales_order

	source = frappe.get_doc(QUOTATION, quotation)
	source.check_permission("read")
	if source.quotation_to != "Customer":
		frappe.throw(
			_("{0} is for a {1}, not a customer. Order it from ERPNext.").format(
				quotation, source.quotation_to
			)
		)
	wanted = _quotation_lines(rows)
	doc = make_sales_order(quotation)
	mapped = {row.quotation_item: row for row in doc.items}
	for line, qty in wanted.items():
		row = mapped.get(line)
		if not row:
			frappe.throw(
				_("A line of {0} is already ordered in full or was removed. Reload the quotation.").format(
					quotation
				)
			)
		if flt(qty, row.precision("qty")) > flt(row.qty, row.precision("qty")):
			frappe.throw(
				_("{0}: only {1} {2} left to order, not {3}.").format(
					row.item_name or row.item_code, f"{flt(row.qty):g}", row.uom, f"{flt(qty):g}"
				)
			)
	doc.items = [row for row in doc.items if wanted.get(row.quotation_item)]
	for index, row in enumerate(doc.items, start=1):
		row.idx = index
		row.qty = wanted[row.quotation_item]
		row.delivery_date = delivery
	doc.delivery_date = delivery
	_link_deal(doc, source.get(deal_field(QUOTATION)) if deal_field(QUOTATION) else None)
	_fill_warehouses(doc)
	doc.run_method("calculate_taxes_and_totals")
	return doc


def _quotation_lines(rows) -> dict:
	"""{quotation line: qty} from the form; lines left at 0 are not ordered now."""
	if not isinstance(rows, list) or not rows:
		frappe.throw(_("Add at least one item."))
	if len(rows) > MAX_LINES:
		frappe.throw(_("An order can have up to {0} items; this one has {1}.").format(MAX_LINES, len(rows)))
	wanted = {}
	for index, row in enumerate(rows, start=1):
		if not isinstance(row, dict) or not row.get("quotation_item"):
			frappe.throw(_("Row {0} has no quotation line.").format(index))
		qty = flt(row.get("qty"))
		if qty < 0:
			frappe.throw(_("Row {0}: the quantity can't be below zero.").format(index))
		if qty:
			wanted[str(row["quotation_item"])] = qty
	if not wanted:
		frappe.throw(_("Type a quantity above 0 for at least one item."))
	return wanted


def _deal_of(party) -> str | None:
	return party["name"] if isinstance(party, dict) and party.get("doctype") == DEAL else None


def _link_deal(doc, deal: str | None):
	"""Point the quotation or order at its CRM Deal, on sites that have the field for it."""
	field = deal_field(doc.doctype)
	if deal and field:
		doc.set(field, deal)


def _future_date(value, label: str):
	day = getdate(value) if value else None
	if day and day < getdate(nowdate()):
		frappe.throw(_("{0} can't be in the past ({1}).").format(label, frappe.format(day, "Date")))
	return day


def _selling_doc(doctype: str, header: dict, lines: list[dict]):
	"""A Quotation or Sales Order with ERPNext's own defaults, taxes and totals, and the rate the
	salesperson typed winning over the price list's (ERPNext keeps the list rate beside it)."""
	company = default_company()
	if not company:
		frappe.throw(_("No company is set as the default. Ask your manager to set one in ERPNext."))
	doc = frappe.new_doc(doctype)
	doc.update({**header, "company": company, "transaction_date": nowdate()})
	for line in lines:
		row = {"item_code": line["item_code"], "qty": line["qty"]}
		if line.get("delivery_date"):
			row["delivery_date"] = line["delivery_date"]
		doc.append("items", row)
	doc.run_method("set_missing_values")
	for row, line in zip(doc.items, lines, strict=True):
		if line["rate"] is not None:
			row.rate = line["rate"]
	if doctype == "Sales Order":
		_fill_warehouses(doc)
	doc.run_method("calculate_taxes_and_totals")
	return doc


def _fill_warehouses(doc):
	"""Stock items ship from the item's default warehouse for the order's company (ERPNext fills it on
	a new line, but not on a line mapped from a quotation made without one); else from Stock
	Settings' default warehouse when it belongs to that company."""
	missing = [row for row in doc.items if not row.warehouse and row.is_stock_item]
	if not missing:
		return
	item_defaults = dict(
		frappe.get_all(
			"Item Default",
			filters={
				"parenttype": "Item",
				"parent": ["in", list({row.item_code for row in missing})],
				"company": doc.company,
				"default_warehouse": ["is", "set"],
			},
			fields=["parent", "default_warehouse"],
			as_list=True,
		)
	)
	default = frappe.db.get_single_value("Stock Settings", "default_warehouse")
	if default and frappe.db.get_value("Warehouse", default, "company") != doc.company:
		default = None
	for row in missing:
		row.warehouse = item_defaults.get(row.item_code) or default
		if not row.warehouse:
			frappe.throw(
				_("{0} has no warehouse to ship from. Ask the office to set its default warehouse.").format(
					row.item_name or row.item_code
				)
			)


def record_lines(doctype: str, name: str) -> list[dict]:
	"""The products on a deal or lead as order lines: ERPNext items with stock and the list rate."""
	from sales_one.stock import lines_for

	if doctype not in (DEAL, LEAD):
		frappe.throw(_("Lines come only from a deal or a lead, not {0}.").format(doctype))
	record = scope.doc(doctype, name)
	products = [row for row in record.products if row.product_code]
	codes = dict(
		frappe.get_all(
			"CRM Product",
			filters={"name": ["in", [row.product_code for row in products]]},
			fields=["name", "product_code"],
			as_list=True,
		)
	)
	items = lines_for([codes[row.product_code] for row in products if codes.get(row.product_code)])
	qty = {codes.get(row.product_code): row.qty for row in products}
	return [{**item, "qty": qty.get(item["name"]) or 0} for item in items]


def _customer_of(party) -> str:
	if not isinstance(party, dict) or not party.get("name"):
		frappe.throw(_("Pick the customer first."))
	doctype, name = party.get("doctype"), party["name"]
	if doctype == "Customer":
		frappe.get_doc("Customer", name).check_permission("read")
		return name
	if doctype not in (DEAL, LEAD):
		frappe.throw(_("A quote or order is for a customer, a deal or a lead, not a {0}.").format(doctype))
	record = scope.doc(doctype, name)
	# the same rule as the deal screen: the customer linked to the deal, else the organisation's
	customer = customer_of_deal(record)
	if not customer:
		frappe.throw(
			_("{0} has no ERPNext customer yet. Set up the customer first.").format(
				record.organization or record.get("lead_name") or name
			)
		)
	if frappe.db.get_value("Customer", customer, "disabled"):
		frappe.throw(
			_("The customer {0} is waiting for the office to check and enable it in ERPNext.").format(
				customer
			)
		)
	return customer


def _lines(rows) -> list[dict]:
	if not isinstance(rows, list) or not rows:
		frappe.throw(_("Add at least one item."))
	if len(rows) > MAX_LINES:
		frappe.throw(
			_("A quotation can have up to {0} items; this one has {1}.").format(MAX_LINES, len(rows))
		)
	lines = []
	for index, row in enumerate(rows, start=1):
		if not isinstance(row, dict) or not row.get("item_code"):
			frappe.throw(_("Row {0} has no item.").format(index))
		qty = flt(row.get("qty"))
		if qty <= 0:
			frappe.throw(_("Row {0} ({1}): type a quantity above 0.").format(index, row["item_code"]))
		rate = None if row.get("rate") in (None, "") else flt(row.get("rate"))
		if rate is not None and rate < 0:
			frappe.throw(_("Row {0} ({1}): the rate can't be below zero.").format(index, row["item_code"]))
		lines.append({"item_code": str(row["item_code"]), "qty": qty, "rate": rate})
	return lines


# --- follow-up -------------------------------------------------------------------------------------


def follow_up(values: dict) -> dict:
	data = _fields(values, ("title", "due_date", "reference_doctype", "reference_docname"))
	if not data.title:
		frappe.throw(_("Type what to do."))
	if not data.due_date:
		frappe.throw(_("Pick the day for the follow-up."))
	if getdate(data.due_date) < getdate(nowdate()):
		frappe.throw(
			_("The follow-up can't be in the past ({0}). Pick today or a later day.").format(
				frappe.format(data.due_date, "Date")
			)
		)
	if data.reference_doctype not in (DEAL, LEAD) or not data.reference_docname:
		frappe.throw(_("Pick the deal or lead the follow-up is for."))
	scope.check_access(data.reference_doctype, data.reference_docname)
	task = frappe.get_doc(
		{
			"doctype": "CRM Task",
			"title": data.title[:140],
			"description": escape_html(data.title),
			"assigned_to": frappe.session.user,
			"status": "Todo",
			"priority": "Medium",
			"due_date": get_datetime(f"{getdate(data.due_date)} {TASK_TIME}"),
			"reference_doctype": data.reference_doctype,
			"reference_docname": data.reference_docname,
		}
	).insert()
	return {"doctype": "CRM Task", "name": task.name}


# --- expense claim ---------------------------------------------------------------------------------


def expense(values: dict) -> dict:
	"""A draft HRMS Expense Claim for the salesperson's Employee; the approver approves it in ERPNext."""
	if not _has_hrms():
		frappe.throw(_("Expense claims need the HR app, which isn't installed."))
	data = _fields(values, ("expense_type", "amount", "expense_date", "description", "bill_photo"))
	if not data.expense_type or not frappe.db.exists("Expense Claim Type", data.expense_type):
		frappe.throw(_("Pick the type of expense from the list."))
	amount = flt(data.amount)
	if amount <= 0:
		frappe.throw(_("Type the amount of the bill (above 0)."))
	expense_date = getdate(data.expense_date or nowdate())
	if expense_date > getdate(nowdate()):
		frappe.throw(
			_("The bill date can't be in the future ({0}).").format(frappe.format(expense_date, "Date"))
		)
	employee = _employee()
	claim = frappe.get_doc(
		{
			"doctype": "Expense Claim",
			"employee": employee.name,
			"company": employee.company,
			"expense_approver": employee.expense_approver,
			"posting_date": nowdate(),
			"expenses": [
				{
					"expense_date": expense_date,
					"expense_type": data.expense_type,
					"amount": amount,
					"description": data.description or None,
				}
			],
		}
	).insert()
	if data.bill_photo:
		attach_own_file(data.bill_photo, "Expense Claim", claim.name)
	return {"doctype": "Expense Claim", "name": claim.name}


def _employee(throw: bool = True):
	employee = frappe.db.get_value(
		"Employee",
		{"user_id": frappe.session.user, "status": "Active"},
		["name", "company", "expense_approver"],
		as_dict=True,
	)
	if not employee and throw:
		frappe.throw(_("Your user isn't linked to an active Employee in HR. Ask HR to link it first."))
	return employee


def _has_hrms() -> bool:
	return "hrms" in frappe.get_installed_apps()


def _fields(values, keys: tuple[str, ...]) -> frappe._dict:
	"""Only the listed fields, as trimmed text."""
	if not isinstance(values, dict):
		frappe.throw(_("The form didn't arrive whole. Try again."))
	return frappe._dict(
		{key: str(values[key]).strip()[:500] if values.get(key) not in (None, "") else "" for key in keys}
	)
