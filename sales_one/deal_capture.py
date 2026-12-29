"""Quick deal capture: the New deal form for a customer who knows the fabric, colour and quantity.

The form starts with an ERPNext Customer (the deal goes under that customer's CRM Organization), then
the contact, the fabric lines (one item each: a fabric, a colour and a dia), the source and the next
action. Saving makes the deal through create.deal, a task for the next action and a note for the
remarks, all in one request.

Sales figures come from Sales Invoices, which sales roles can't open in ERPNext: as on the customer
page (customers.py), they are read here only for a customer the caller may read, and only dates,
quantities, rates and totals leave this module.
"""

import frappe
from frappe import _
from frappe.query_builder import Order
from frappe.query_builder.functions import Max, Min, Sum
from frappe.utils import add_days, escape_html, flt, getdate, nowdate

from sales_one import closing_date, create, customers, deal_customer, stock, stock_board
from sales_one.activity import DEAL
from sales_one.capture import mobile_pattern
from sales_one.deal_form import CUSTOMER_FIELD

CUSTOMER = "Customer"
CONTACT = "Contact"
RECENT_CUSTOMERS = 4
RECENT_DEALS = 40
# the design's banner: dues more than 60 days past their due date
OVERDUE_DAYS = 60
# the Stock page finds every stock item; a lead or deal takes only those that are sold
SOLD = {"is_sales_item": 1}
BOUGHT_FABRICS = 8
# how many of its latest invoices are read for them
BOUGHT_INVOICES = 500
REMARKS_LENGTH = 2000
# what the Sales Person does next, and the task it makes; {0} is the customer
NEXT_ACTIONS = {
	"Send swatch / sample": "Send swatch / sample to {0}",
	"Send quotation": "Send quotation to {0}",
	"Lab dip / colour OK": "Get lab dip / colour OK from {0}",
	"Call back": "Call back {0}",
	"Visit": "Visit {0}",
	"Await PO": "Await PO from {0}",
}


def options() -> dict:
	"""The form's chips: the CRM's lead sources and the next actions."""
	return {
		"sources": frappe.get_all("CRM Lead Source", pluck="name", order_by="name asc"),
		"next_actions": [{"label": label, "task": task} for label, task in NEXT_ACTIONS.items()],
		"needs_closing_date": closing_date.needed(),
	}


# --- customer -------------------------------------------------------------------------------------


def find_customers(text: str | None) -> dict:
	"""With text: customers by name, mobile, GSTIN or PAN. Without: the user's recent ones, from the
	deals they made last."""
	if text and text.strip():
		rows = customers.search(text, 0)["rows"]
		return {"recent": [], "rows": [_customer_row(row) for row in rows]}
	return {"recent": _recent_customers(), "rows": []}


def _customer_row(row) -> dict:
	return {
		"name": row.name,
		"customer_name": row.customer_name,
		"territory": row.territory,
		"gstin": row.get("gstin"),
		"overdue": flt(row.get("overdue")),
	}


def _recent_customers() -> list[dict]:
	if not frappe.get_meta(DEAL).has_field(CUSTOMER_FIELD):
		return []
	names = frappe.get_list(
		DEAL,
		filters={"deal_owner": frappe.session.user, CUSTOMER_FIELD: ["is", "set"]},
		pluck=CUSTOMER_FIELD,
		order_by="creation desc",
		limit_page_length=RECENT_DEALS,
	)
	names = list(dict.fromkeys(names))[:RECENT_CUSTOMERS]
	if not names:
		return []
	shown = {
		row.name: row
		for row in frappe.get_list(
			CUSTOMER,
			filters={"name": ["in", names], "disabled": 0},
			fields=["name", "customer_name"],
		)
	}
	return [{"name": n, "customer_name": shown[n].customer_name} for n in names if n in shown]


def customer(name: str) -> dict:
	"""The picked customer: its card, its dues long overdue, and its contacts, last used first."""
	doc = frappe.get_doc(CUSTOMER, name)
	doc.check_permission("read")
	return {
		"name": doc.name,
		"customer_name": doc.customer_name,
		"territory": doc.territory,
		"gstin": doc.get("gstin"),
		"city": customers._city(doc.customer_primary_address),
		"long_overdue": _long_overdue(doc.name),
		"contacts": contacts(doc.name),
	}


def _long_overdue(customer_name: str) -> float:
	invoice = frappe.qb.DocType("Sales Invoice")
	row = (
		frappe.qb.from_(invoice)
		.select(Sum(invoice.outstanding_amount))
		.where(
			(invoice.customer == customer_name)
			& (invoice.docstatus == 1)
			& (invoice.outstanding_amount > 0)
			& (invoice.due_date < add_days(nowdate(), -OVERDUE_DAYS))
		)
	).run()
	return flt(row[0][0] if row else 0)


def contacts(customer_name: str) -> list[dict]:
	"""The customer's contacts the user may read: the main contact of its latest deal first, then its
	primary contact."""
	if not frappe.has_permission(CONTACT, "read"):
		return []
	names = frappe.get_all(
		"Dynamic Link",
		filters={"parenttype": CONTACT, "link_doctype": CUSTOMER, "link_name": customer_name},
		pluck="parent",
	)
	if not names:
		return []
	rows = frappe.get_list(
		CONTACT,
		filters={"name": ["in", names]},
		fields=["name", "full_name", "mobile_no", "email_id", "designation", "is_primary_contact"],
		limit_page_length=50,
	)
	last = _last_deal_of(customer_name, [row.name for row in rows])
	for row in rows:
		row["last_deal"] = last.get(row.name)
	rows.sort(key=lambda r: (str(r.last_deal or ""), r.is_primary_contact, r.full_name or ""), reverse=True)
	return rows


def _last_deal_of(customer_name: str, contact_names: list[str]) -> dict:
	"""{contact: when the latest deal for this customer had it as its main contact}."""
	if not contact_names or not frappe.get_meta(DEAL).has_field(CUSTOMER_FIELD):
		return {}
	link = frappe.qb.DocType("CRM Contacts")
	deal = frappe.qb.DocType(DEAL)
	rows = (
		frappe.qb.from_(link)
		.join(deal)
		.on(deal.name == link.parent)
		.select(link.contact, Max(deal.creation))
		.where(
			(link.parenttype == DEAL)
			& (link.is_primary == 1)
			& link.contact.isin(contact_names)
			& (deal[CUSTOMER_FIELD] == customer_name)
		)
		.groupby(link.contact)
	).run()
	return dict(rows)


# --- fabrics --------------------------------------------------------------------------------------


def fabrics(customer_name: str | None, text: str | None, start: int = 0) -> dict:
	"""Fabric cards for the product picker (ProductPicker.vue), only what is sold. With text, what the
	stock search finds, a page at a time; without, the fabrics this customer bought before. Each card
	says when the customer last bought it."""
	bought = _bought(customer_name) if customer_name else {}
	more = False
	if text and text.strip():
		found = stock_board.board(text, start, SOLD)
		cards, more = found["fabrics"], found["more"]
	elif bought:
		names = list(bought)[:BOUGHT_FABRICS]
		items = stock_board.read_items({**SOLD, "commercial_name": ["in", names]})
		cards = stock_board.fabric_cards(items, {}, every_row=True)
	else:
		cards = []
	for card in cards:
		card["available"] = flt(sum(row["available"] for row in card["rows"]))
		card["in_stock_colours"] = sum(1 for row in card["rows"] if row["available"] > 0)
		card["last"] = bought.get(card["fabric"].upper())
	# the fabrics bought before first, latest first; the rest in the stock search's order
	order = {fabric: index for index, fabric in enumerate(bought)}
	cards.sort(key=lambda card: order.get(card["fabric"].upper(), len(order)))
	return {"fabrics": cards, "bought_before": bool(bought), "more": more}


def _bought(customer_name: str) -> dict:
	"""{FABRIC: the customer's latest invoice line of it (date, qty, rate)}, latest first."""
	frappe.get_doc(CUSTOMER, customer_name).check_permission("read")
	if not stock_board.has_fabrics():
		return {}
	# the invoices first: a large customer has tens of thousands, and joining them all takes seconds
	invoices = frappe.get_all(
		"Sales Invoice",
		filters={"customer": customer_name, "docstatus": 1, "is_return": 0},
		fields=["name", "posting_date"],
		order_by="posting_date desc, creation desc",
		limit=BOUGHT_INVOICES,
	)
	if not invoices:
		return {}
	line = frappe.qb.DocType("Sales Invoice Item")
	item = frappe.qb.DocType("Item")
	query = (
		frappe.qb.from_(line)
		.join(item)
		.on(item.name == line.item_code)
		.select(line.parent, item.commercial_name, line.qty, line.rate)
		.where(line.parent.isin([row.name for row in invoices]))
		.where(item.commercial_name.isnotnull() & (item.commercial_name != ""))
		.orderby(line.idx)
	)
	if (listed := stock.prefix_criterion(item.item_code)) is not None:
		query = query.where(listed)
	order = {row.name: index for index, row in enumerate(invoices)}
	rows = sorted(query.run(as_dict=True), key=lambda row: order[row.parent])
	bought = {}
	for row in rows:
		bought.setdefault(
			row.commercial_name.strip().upper(),
			{"date": invoices[order[row.parent]].posting_date, "qty": flt(row.qty), "rate": flt(row.rate)},
		)
	return bought


def colour(fabric: str, colour_name: str | None, uom: str, customer_name: str | None) -> dict:
	"""One colour's dias with their stock, and the rate each was last billed to this customer."""
	result = stock_board.colour_stock(fabric, colour_name or "", uom, SOLD)
	billed = _last_billed(customer_name, [dia["name"] for dia in result["dias"]]) if customer_name else {}
	for dia in result["dias"]:
		dia["last_billed"] = billed.get(dia["name"])
	return result


def _last_billed(customer_name: str, item_codes: list[str]) -> dict:
	"""{item: {rate, date}} of the customer's latest invoice line of each item."""
	frappe.get_doc(CUSTOMER, customer_name).check_permission("read")
	if not item_codes:
		return {}
	invoice = frappe.qb.DocType("Sales Invoice")
	line = frappe.qb.DocType("Sales Invoice Item")
	rows = (
		frappe.qb.from_(line)
		.join(invoice)
		.on(invoice.name == line.parent)
		.select(line.item_code, line.rate, invoice.posting_date)
		.where(
			(invoice.customer == customer_name)
			& (invoice.docstatus == 1)
			& (invoice.is_return == 0)
			& line.item_code.isin(item_codes)
		)
		.orderby(invoice.posting_date, order=Order.desc)
		.orderby(invoice.creation, order=Order.desc)
	).run(as_dict=True)
	billed = {}
	for row in rows:
		billed.setdefault(row.item_code, {"rate": flt(row.rate), "date": row.posting_date})
	return billed


# --- save -----------------------------------------------------------------------------------------


def save(values: dict) -> dict:
	"""Make the deal, its next-action task and its remarks note. A mobile number already on an open
	deal makes nothing: the form gets that record back, as on the old form (create.deal)."""
	data = create._fields(
		values,
		(
			"customer",
			"organization_name",
			"contact",
			"first_name",
			"last_name",
			"mobile_no",
			"email",
			"designation",
			"source",
			"next_action",
			"due_date",
			"expected_closure_date",
		),
	)
	remarks = str(values.get("remarks") or "").strip()[:REMARKS_LENGTH]
	items = create.checked_products(values.get("items"))
	for index, row in enumerate(items, start=1):
		if row["qty"] <= 0:
			frappe.throw(_("Fabric {0} ({1}): type the quantity.").format(index, row["item_code"]))
		if row["rate"] <= 0:
			frappe.throw(_("Fabric {0} ({1}): type a rate above zero.").format(index, row["item_code"]))
	if not data.source:
		frappe.throw(_("Pick the source."))
	if data.next_action not in NEXT_ACTIONS:
		frappe.throw(_("Pick the next action."))
	if not data.due_date:
		frappe.throw(_("Pick when the next action is due."))
	if getdate(data.due_date) < getdate(nowdate()):
		frappe.throw(_("The next action can't be due in the past. Pick today or a later day."))

	closing_date.check(data.expected_closure_date)

	if data.customer:
		doc = frappe.get_doc(CUSTOMER, data.customer)
		doc.check_permission("read")
		customer_name = doc.customer_name
		organization = _organization_of(doc.name)
		party = {"customer": doc.name}
		party.update({"organization": organization} if organization else {"organization_name": customer_name})
	elif data.organization_name:
		party = {"organization_name": data.organization_name}
		customer_name = data.organization_name
	else:
		frappe.throw(_("Pick the customer, or type the name of a new one."))

	person = (
		{"contact": data.contact}
		if data.contact
		else {key: data[key] for key in ("first_name", "last_name", "mobile_no", "email")}
	)
	made = create.deal(
		{
			**party,
			**person,
			"source": data.source,
			"expected_closure_date": data.expected_closure_date,
			"items": items,
		}
	)
	if made.get("existing"):
		return made
	deal = made["name"]
	contact = data.contact or _new_contact(deal, data.mobile_no)
	if contact and data.customer:
		deal_customer.keep_main_contact(deal, contact)
	if contact and data.designation and not data.contact:
		_set_designation(contact, data.designation)
	title = NEXT_ACTIONS[data.next_action].format(customer_name)
	create.follow_up(
		{"title": title, "due_date": data.due_date, "reference_doctype": DEAL, "reference_docname": deal}
	)
	if remarks:
		frappe.get_doc(
			{
				"doctype": "FCRM Note",
				"title": _("Remarks"),
				"content": escape_html(remarks).replace("\n", "<br>"),
				"reference_doctype": DEAL,
				"reference_docname": deal,
			}
		).insert()
	doc = frappe.get_doc(DEAL, deal)
	return {
		"doctype": DEAL,
		"name": deal,
		"customer": data.customer or None,
		"customer_name": customer_name,
		"value": flt(doc.expected_deal_value),
		"qty": flt(sum(row["qty"] for row in items)),
		"lines": len(items),
		"task": {"title": title, "due_date": data.due_date},
	}


def _organization_of(customer_name: str) -> str | None:
	"""The CRM Organization a deal for this customer goes under: Pranera CRM's own (it makes one with
	the customer's name when there is none); without Pranera CRM, the one named like the customer."""
	if "pranera_crm" in frappe.get_installed_apps():
		from pranera_crm.erpnext_customer import organization_for_existing_customer

		return organization_for_existing_customer(customer_name)
	title = frappe.db.get_value(CUSTOMER, customer_name, "customer_name")
	return frappe.db.exists("CRM Organization", {"organization_name": title}) or None


def _new_contact(deal: str, mobile_no: str) -> str | None:
	"""The contact CRM made (or found) for the typed mobile number, among the deal's contacts."""
	if not mobile_no:
		return None
	names = frappe.get_all("CRM Contacts", filters={"parenttype": DEAL, "parent": deal}, pluck="contact")
	pattern = mobile_pattern(mobile_no)
	if not names or not pattern:
		return None
	return frappe.db.get_value(CONTACT, {"name": ["in", names], "mobile_no": ["like", pattern]}, "name")


def _set_designation(name: str, designation: str):
	"""A new contact's role (Owner, Purchase, ...), kept on the Contact CRM made for the deal."""
	contact = frappe.get_doc(CONTACT, name)
	if contact.has_permission("write"):
		contact.designation = designation[:140]
		contact.save()
