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

from sales_one.activity import DEAL, LEAD
from sales_one.capture import (
	TASK_TIME,
	attach_own_file,
	clean_mobile,
	match,
	mobile_pattern,
	territory_for,
)

MAX_LINES = 50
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
	}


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
	return {"existing": _existing(mobile), "customers": _customers_with(pattern)}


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
	data = _fields(values, ("first_name", "organization", "mobile_no", "email", "city", "source"))
	data.mobile_no = clean_mobile(data.mobile_no)
	if not data.first_name:
		frappe.throw(_("Type the person's name."))
	existing = _existing(data.mobile_no)
	if existing:
		return {"existing": existing}
	doc = frappe.new_doc(LEAD)
	doc.update(
		{
			"first_name": data.first_name,
			"organization": data.organization,
			"mobile_no": data.mobile_no,
			"email": data.email,
			"source": _source(data.source),
			"territory": territory_for(data.city),
			"lead_owner": frappe.session.user,
		}
	)
	doc.insert()
	return {"doctype": LEAD, "name": doc.name}


def deal(values: dict) -> dict:
	from crm.fcrm.doctype.crm_deal.crm_deal import create_deal

	data = _fields(
		values,
		(
			"organization",
			"organization_name",
			"first_name",
			"mobile_no",
			"expected_deal_value",
			"expected_closure_date",
		),
	)
	if data.organization:
		frappe.get_doc("CRM Organization", data.organization).check_permission("read")
	elif not data.organization_name:
		frappe.throw(_("Pick the organisation, or type the name of a new one."))
	contact = None
	if data.mobile_no:
		data.mobile_no = clean_mobile(data.mobile_no)
		existing = _existing(data.mobile_no)
		# a contact of the organisation the deal is for becomes the deal's contact
		if existing and existing["kind"] == "contact" and existing["organization"] == data.organization:
			contact = existing["contact"]
		elif existing:
			return {"existing": existing}
	if data.expected_closure_date and getdate(data.expected_closure_date) < getdate(nowdate()):
		frappe.throw(
			_("The expected closing date can't be in the past ({0}).").format(
				frappe.format(data.expected_closure_date, "Date")
			)
		)
	value = flt(data.expected_deal_value)
	if value < 0:
		frappe.throw(_("The expected value can't be below zero ({0}).").format(value))
	name = create_deal(
		{
			"organization": data.organization or None,
			"organization_name": None if data.organization else data.organization_name,
			"contact": contact,
			"first_name": None if contact else data.first_name or None,
			"mobile_no": None if contact else data.mobile_no or None,
			"expected_deal_value": value or None,
			"expected_closure_date": data.expected_closure_date or None,
			"status": _first_status(DEAL),
			"deal_owner": frappe.session.user,
		}
	)
	return {"doctype": DEAL, "name": name}


def _existing(mobile_no: str) -> dict | None:
	found = match(mobile_no)
	return None if found["kind"] == "new" else found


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
	customer = _customer_of(values.get("party"))
	valid_till = getdate(values.get("valid_till")) if values.get("valid_till") else None
	if valid_till and valid_till < getdate(nowdate()):
		frappe.throw(_("Valid till can't be in the past ({0}).").format(frappe.format(valid_till, "Date")))
	lines = _lines(values.get("items"))
	company = default_company()
	if not company:
		frappe.throw(_("No company is set as the default. Ask your manager to set one in ERPNext."))

	doc = frappe.new_doc("Quotation")
	doc.update(
		{
			"quotation_to": "Customer",
			"party_name": customer,
			"company": company,
			"order_type": "Sales",
			"transaction_date": nowdate(),
			"valid_till": valid_till,
		}
	)
	for line in lines:
		doc.append("items", {"item_code": line["item_code"], "qty": line["qty"]})
	doc.run_method("set_missing_values")
	# the rate the salesperson typed wins over the price list's (ERPNext keeps the list rate beside it)
	for row, line in zip(doc.items, lines, strict=True):
		if line["rate"] is not None:
			row.rate = line["rate"]
	doc.run_method("calculate_taxes_and_totals")
	doc.insert()
	doc.submit()
	return {"doctype": "Quotation", "name": doc.name}


def _customer_of(party) -> str:
	if not isinstance(party, dict) or not party.get("name"):
		frappe.throw(_("Pick the customer first."))
	doctype, name = party.get("doctype"), party["name"]
	if doctype == "Customer":
		frappe.get_doc("Customer", name).check_permission("read")
		return name
	if doctype not in (DEAL, LEAD):
		frappe.throw(_("A quotation is for a customer, a deal or a lead, not a {0}.").format(doctype))
	record = frappe.get_doc(doctype, name)
	record.check_permission("read")
	# the same rule as the deal screen's quotes: the ERPNext customer with the organisation's name
	customer = record.organization and frappe.get_list(
		"Customer", filters={"customer_name": record.organization}, pluck="name", limit_page_length=1
	)
	if not customer:
		frappe.throw(
			_("{0} isn't an ERPNext customer yet, so it can't get a quotation. Pick the customer.").format(
				record.organization or name
			)
		)
	return customer[0]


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
	frappe.get_doc(data.reference_doctype, data.reference_docname).check_permission("read")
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
