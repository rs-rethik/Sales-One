"""What a new quotation or sales order starts with and must meet before ERPNext takes it.

- Sites make fields mandatory that ERPNext can't fill (the series, payment and delivery terms): the form
  asks for them, starting from the customer's last document.
- An order made from a deal follows Pranera's own rules for it (textiles_and_garments): the deal's items,
  each quantity within the tolerance, and the series its fabrics allow.
- Where the site has a workflow, a finished document takes its next step ("Send for T&A") rather than
  being submitted past it.
"""

import json

import frappe
from frappe import _
from frappe.model.workflow import get_transitions, get_workflow, is_transition_condition_satisfied
from frappe.query_builder.functions import Count
from frappe.utils import add_days, cstr, flt, nowdate, strip_html

from sales_one import deal_capture, products, scope, stock
from sales_one.activity import DEAL, LEAD
from sales_one.crm_lines import item_codes
from sales_one.documents import QUOTATION, SALES_ORDER, deal_field

ASKED_TYPES = ("Select", "Data", "Small Text", "Text", "Link", "Date")
SERIES = "naming_series"
CONTACT = "contact_person"
TEAM = "sales_team"
BILLED_FROM = "company_address"
# how much of a series has to be billed from one address for the form to follow it
SERIES_SHARE = 0.75
# the form has its own places for these
FORM_FIELDS = ("customer", "party_name", "delivery_date", "valid_till")
# what belongs to the customer: never taken from another customer's document
CUSTOMERS_OWN = ("delivery_to", CONTACT)
DEAL_SERIES = "custom_sales_order_naming_series"
MAX_CHOICES = 100


def start(doctype: str, party: dict | None = None, quotation: str | None = None) -> dict:
	"""Everything the form needs once it knows who the document is for."""
	from sales_one.create import _customer_of

	if doctype not in (QUOTATION, SALES_ORDER):
		frappe.throw(_("Only a quotation or a sales order starts here, not a {0}.").format(doctype))
	if quotation:
		source = frappe.get_doc(QUOTATION, quotation)
		source.check_permission("read")
		if source.quotation_to != "Customer":
			frappe.throw(_("{0} isn't for a customer. Order it from ERPNext.").format(quotation))
		customer, deal = source.party_name, _deal(source.get(deal_field(QUOTATION) or ""))
	else:
		customer = _customer_of(party)
		deal = scope.doc(DEAL, party["name"]) if party["doctype"] == DEAL else None
	doc = _empty(doctype, customer)
	fields = asked(doc, deal)
	address = _asked_address(doc, source if quotation else None)
	for field in fields:
		if field["fieldname"] != TEAM:
			doc.set(field["fieldname"], field["value"])
	series = next((field["options"] for field in fields if field["fieldname"] == SERIES), [])
	return {
		"customer": customer,
		"customer_name": frappe.db.get_value("Customer", customer, "customer_name") or customer,
		"long_overdue": deal_capture._long_overdue(customer),
		"fields": _with_address(fields, address),
		# a series the office bills from another address ("SURATSO" from Surat): the form follows it
		"billed_from": _series_addresses(doc, series, address),
		"lines": _lines_of(party, customer) if not quotation else [],
		# from a quotation, whose lines the form has: how each item is shown, and its stock
		"items": products.shown([row.item_code for row in source.items]) if quotation else {},
		"deal": _deal_rule(deal) if deal and doctype == SALES_ORDER and not quotation else None,
		"step": _step(doc),
		# the step can depend on the series: the form shows the right one as it changes
		"steps": {option: _step(doc, option) for option in series},
	}


def _empty(doctype: str, customer: str):
	from sales_one.create import default_company

	doc = frappe.new_doc(doctype)
	doc.company = default_company()
	doc.update(
		{"quotation_to": "Customer", "party_name": customer}
		if doctype == QUOTATION
		else {"customer": customer}
	)
	doc.order_type = "Sales"
	doc.run_method("set_missing_values")
	return doc


def _deal(name: str | None):
	return frappe.get_doc(DEAL, name) if name and frappe.db.exists(DEAL, name) else None


def _lines_of(party: dict, customer: str) -> list[dict]:
	"""A deal's or lead's own products, at its rates."""
	if party["doctype"] not in (DEAL, LEAD):
		return []
	lines = products.lines(party["doctype"], party["name"])
	billed = deal_capture._last_billed(customer, [line["item_code"] for line in lines])
	for line in lines:
		# a rate of 0 on a deal is one nobody typed
		line["rate"] = flt(line["rate"]) or None
		line["last_billed"] = billed.get(line["item_code"])
	return lines


# --- the fields a site makes mandatory --------------------------------------------------------------


def asked(doc, deal=None) -> list[dict]:
	"""The mandatory fields still empty after ERPNext filled what it can, each with a value to start from."""
	fields = [
		field
		for field in doc.meta.fields
		if field.reqd
		and field.fieldtype in ASKED_TYPES
		and field.fieldname not in FORM_FIELDS
		and doc.get(field.fieldname) in (None, "")
	]
	customer = doc.get("customer") or doc.get("party_name")
	party_field = "customer" if doc.meta.has_field("customer") else "party_name"
	last = _last(doc, fields, {party_field: customer}) if fields else {}
	own = _last(doc, fields, {"owner": frappe.session.user}) if fields else {}
	rows = []
	for field in fields:
		name = field.fieldname
		options = _choices(field, customer, doc)
		if name == SERIES and doc.doctype == SALES_ORDER and deal:
			options = [option for option in options if option in _deal_series(deal, options)]
		values = [last.get(name)]
		if name == SERIES and doc.doctype == SALES_ORDER and deal:
			values.insert(0, deal.get(DEAL_SERIES))
		if name not in CUSTOMERS_OWN:
			values.append(own.get(name))
		if options and (len(options) == 1 or name == CONTACT):
			values.append(options[0]["value"] if isinstance(options[0], dict) else options[0])
		if name == "delivery_to":
			values.append(frappe.db.get_value("Customer", customer, "customer_name"))
		known = [option["value"] if isinstance(option, dict) else option for option in options or []]
		value = next((cstr(v) for v in values if v and (options is None or v in known)), "")
		rows.append(
			{
				"fieldname": name,
				"label": _(field.label),
				"type": field.fieldtype,
				"options": options,
				"value": value,
				"last": last.name if last and value and value == cstr(last.get(name)) else None,
			}
		)
	person = _asked_person(doc) if doc.doctype == SALES_ORDER else None
	return [*rows, person] if person else rows


def _last(doc, fields, filters: dict) -> frappe._dict:
	"""The latest document not cancelled, for its terms: only the asked fields leave here, for a customer
	the user may read or the user's own."""
	rows = frappe.get_all(
		doc.doctype,
		filters={**filters, "company": doc.company, "docstatus": ["<", 2]},
		fields=["name", *[field.fieldname for field in fields]],
		order_by="creation desc",
		limit=1,
	)
	return rows[0] if rows else frappe._dict()


def _choices(field, customer: str, doc) -> list | None:
	"""What the field can be; None when it is typed."""
	if field.fieldtype == "Select":
		return [option.strip() for option in (field.options or "").split("\n") if option.strip()]
	if field.fieldtype != "Link":
		return None
	if field.options == "Contact":
		return [
			{"value": row.name, "label": row.full_name or row.name} for row in deal_capture.contacts(customer)
		]
	filters = {"company": doc.company} if frappe.get_meta(field.options).has_field("company") else {}
	return frappe.get_list(field.options, filters=filters, pluck="name", limit_page_length=MAX_CHOICES)


def fill(doc, values: dict | None, deal: str | None = None):
	"""Put the form's answers on the document; what the form left out keeps its starting value."""
	values = values if isinstance(values, dict) else {}
	deal = _deal(deal)
	person = None
	for field in asked(doc, deal):
		name = field["fieldname"]
		value = cstr(values[name]).strip()[:500] if name in values else field["value"]
		if not value:
			frappe.throw(_("Fill in {0}.").format(field["label"]))
		known = [option["value"] if isinstance(option, dict) else option for option in field["options"] or []]
		if field["options"] is not None and value not in known:
			frappe.throw(_("{0} can't be used as the {1} here. Pick another.").format(value, field["label"]))
		if name == TEAM:
			person = value
			continue
		doc.set(name, value)
		if name == CONTACT:
			from frappe.contacts.doctype.contact.contact import get_contact_details

			details = get_contact_details(value)
			doc.update({key: details.get(key) for key in details if doc.meta.has_field(key)})
	if doc.doctype == SALES_ORDER:
		_fill_sales_team(doc, person)


# --- the address it is billed from ------------------------------------------------------------------


def _addresses(company: str) -> dict:
	"""{the company's own address: its state}."""
	rows = frappe.get_all(
		"Address",
		filters=[
			["Dynamic Link", "link_doctype", "=", "Company"],
			["Dynamic Link", "link_name", "=", company],
			["disabled", "=", 0],
		],
		fields=["name", "state"],
		order_by="name",
	)
	return {row.name: row.state for row in rows}


def _asked_address(doc, quotation=None) -> dict | None:
	"""Which of the company's addresses bills it, asked when there is a choice: with the customer's state it
	decides between CGST with SGST and IGST. Starts from ERPNext's own, or the quotation's."""
	if not doc.meta.has_field(BILLED_FROM):
		return None
	addresses = _addresses(doc.company)
	if len(addresses) < 2:
		return None
	value = (quotation.get(BILLED_FROM) if quotation else None) or doc.get(BILLED_FROM)
	return {
		"fieldname": BILLED_FROM,
		"label": _("Billed from"),
		"type": "Link",
		"options": [
			{"value": name, "label": f"{name} · {state}" if state else name, "short": name}
			for name, state in addresses.items()
		],
		"value": value if value in addresses else "",
		"last": None,
	}


def _with_address(fields: list[dict], address: dict | None) -> list[dict]:
	"""After the series, which can change it."""
	if not address:
		return fields
	at = next((i + 1 for i, field in enumerate(fields) if field["fieldname"] == SERIES), 0)
	return [*fields[:at], address, *fields[at:]]


def _series_addresses(doc, series: list[str], address: dict | None) -> dict:
	"""{series: the address nearly all its documents of the last year are billed from}; a mixed one has none."""
	if not address or not series:
		return {}
	table = frappe.qb.DocType(doc.doctype)
	rows = (
		frappe.qb.from_(table)
		.select(table.naming_series, table[BILLED_FROM], Count(table.name))
		.where(
			(table.company == doc.company)
			& (table.docstatus < 2)
			& (table.creation > add_days(nowdate(), -365))
			& table.naming_series.isin(series)
			& table[BILLED_FROM].isin([option["value"] for option in address["options"]])
		)
		.groupby(table.naming_series, table[BILLED_FROM])
	).run()
	totals = {}
	for name, _address, count in rows:
		totals[name] = totals.get(name, 0) + count
	return {name: used for name, used, count in rows if count >= totals[name] * SERIES_SHARE}


def billed_from(doctype: str, values: dict) -> dict:
	"""The address the form chose, for the new document; empty leaves it to ERPNext."""
	from sales_one.create import default_company

	fields = values.get("fields")
	name = cstr(fields.get(BILLED_FROM)).strip() if isinstance(fields, dict) else ""
	if not name or not frappe.get_meta(doctype).has_field(BILLED_FROM):
		return {}
	if name not in _addresses(default_company()):
		frappe.throw(_("{0} isn't an address the company bills from. Pick another.").format(name))
	return {BILLED_FROM: name}


def bill_from(doc, address: dict):
	"""Bill an order mapped from a quotation from another address than the quotation's: ERPNext then works
	its taxes out again."""
	if not address or doc.get(BILLED_FROM) == address[BILLED_FROM]:
		return
	doc.update(
		{
			field: None
			for field in ("company_address_display", "company_gstin", "taxes_and_charges", "tax_category")
			if doc.meta.has_field(field)
		}
	)
	doc.set("taxes", [])
	doc.update(address)
	doc.run_method("set_missing_values")
	doc.run_method("calculate_taxes_and_totals")


# --- the sales team ---------------------------------------------------------------------------------


def _team(customer: str) -> list[dict]:
	"""The customer's own Sales Team; nothing when ERPNext would refuse one of its people (disabled, or a
	manager who has become a group)."""
	rows = frappe.get_all(
		"Sales Team",
		filters={"parenttype": "Customer", "parent": customer},
		fields=["sales_person", "allocated_percentage", "commission_rate"],
		order_by="idx",
	)
	usable = _usable({row.sales_person for row in rows})
	return rows if all(row.sales_person in usable for row in rows) else []


def _usable(people) -> set:
	return set(
		frappe.get_all(
			"Sales Person",
			filters={"name": ["in", list(people)], "enabled": 1, "is_group": 0},
			pluck="name",
		)
		if people
		else []
	)


def _asked_person(doc) -> dict | None:
	"""The Sales Person, asked for only when the order needs one and the customer's team can't be used:
	the one on the customer's latest order that still can be, else the user."""
	field = doc.meta.get_field(TEAM)
	if not field or not field.reqd or _team(doc.customer):
		return None
	people = frappe.get_list(
		"Sales Person",
		filters={"enabled": 1, "is_group": 0},
		pluck="name",
		order_by="name",
		limit_page_length=0,
	)
	order, team = frappe.qb.DocType(SALES_ORDER), frappe.qb.DocType("Sales Team")
	last = (
		frappe.qb.from_(team)
		.join(order)
		.on((team.parent == order.name) & (team.parenttype == SALES_ORDER))
		.select(team.sales_person)
		.where(
			(order.customer == doc.customer) & (order.docstatus < 2) & team.sales_person.isin(people or [""])
		)
		.orderby(order.creation, order=frappe.qb.desc)
		.limit(1)
	).run()
	own = scope.sales_person_of(frappe.session.user)
	value = last[0][0] if last else (own if own in people else "")
	return {
		"fieldname": TEAM,
		"label": _("Sales Person"),
		"type": "Link",
		"options": people,
		"value": value,
		"last": None,
	}


def _fill_sales_team(doc, person: str | None):
	"""The customer's own Sales Team, as ERPNext's form fills it; else the Sales Person picked."""
	if not doc.meta.has_field(TEAM):
		return
	doc.set(TEAM, [])
	for row in _team(doc.customer) or (
		[{"sales_person": person, "allocated_percentage": 100}] if person else []
	):
		doc.append(TEAM, row)


# --- an order from a deal ---------------------------------------------------------------------------


def _rules():
	"""Pranera's own rules for a deal's order, where that app is installed."""
	if "textiles_and_garments" not in frappe.get_installed_apps():
		return None
	from textiles_and_garments.api import crm

	return crm if hasattr(crm, "_check_order_matches_deal") and hasattr(crm, "_get_deal_series") else None


def _deal_series(deal, options: list) -> list:
	rules = _rules()
	return rules._get_deal_series(deal.products)["series"] if rules else options


def _deal_rule(deal) -> dict | None:
	"""What the order's lines are held to: each of the deal's items with its quantity."""
	if not _rules():
		return None
	from textiles_and_garments.utils.so_deal_match import QTY_TOLERANCE_PERCENT

	codes = item_codes(deal.products)
	found = set(stock.enabled_items([code for code in codes if code]))
	return {
		"name": deal.name,
		"tolerance": QTY_TOLERANCE_PERCENT,
		"lines": [
			{"item_code": code, "qty": flt(row.qty)}
			for code, row in zip(codes, deal.products, strict=True)
			if code in found
		],
		# lines that name no item: the order can't match until the deal is corrected
		"unknown": [
			row.product_name or row.product_code or _("Row {0}").format(row.idx)
			for code, row in zip(codes, deal.products, strict=True)
			if code not in found
		],
	}


def check_deal(doc, deal: str | None):
	"""Refuse an order that doesn't match the deal it was made from."""
	rules = _rules()
	if not rules or not deal:
		return
	source = frappe.get_doc(DEAL, deal)
	rules._check_order_matches_deal(doc, source, item_codes(source.products))


# --- the totals -------------------------------------------------------------------------------------


def totals(doctype: str, values) -> dict:
	"""The taxes and totals ERPNext gives the form's lines, from the same document that is then saved.
	Nothing is saved here."""
	from sales_one import create

	if not isinstance(values, dict):
		frappe.throw(_("The items didn't arrive whole. Try again."))
	doc = (
		create.quotation_doc({**values, "valid_till": None})
		if doctype == QUOTATION
		else create.order_doc(values, nowdate())
	)
	abbr = frappe.get_cached_value("Company", doc.company, "abbr")
	return {
		"currency": doc.currency,
		"net_total": doc.net_total,
		"template": doc.taxes_and_charges,
		"taxes": [
			{"label": _tax_name(row, abbr), "rate": _rate(doc, row), "amount": row.tax_amount}
			for row in doc.taxes
			if flt(row.tax_amount)
		],
		"rounding": 0 if doc.disable_rounded_total else flt(doc.rounding_adjustment),
		"grand_total": doc.grand_total if doc.disable_rounded_total else doc.rounded_total or doc.grand_total,
	}


def _tax_name(tax, abbr: str) -> str:
	"""The tax without the company's code: "Sales CGST", not "Sales CGST - PSS"."""
	return (strip_html(tax.description or "").strip() or tax.account_head).removesuffix(f" - {abbr}")


def _rate(doc, tax) -> float | None:
	"""The tax's percentage; None when it isn't one, or the items differ. An item's own tax template wins
	over the rate on the document, as in ERPNext."""
	if tax.charge_type != "On Net Total":
		return None
	rates = {
		flt(json.loads(item.item_tax_rate or "{}").get(tax.account_head, tax.rate)) for item in doc.items
	}
	return rates.pop() if len(rates) == 1 else None


# --- the next step ----------------------------------------------------------------------------------


def _step(doc, series: str | None = None) -> str | None:
	"""What the user may do with the finished document: its workflow's action, else Submit; None when all
	they can do is leave a draft."""
	workflow = _workflow(doc.doctype)
	if not workflow:
		return "Submit" if frappe.has_permission(doc.doctype, "submit") else None
	if series:
		doc.set(SERIES, series)
	roles = frappe.get_roles()
	for move in workflow.transitions:
		if move.state != workflow.states[0].state or move.allowed not in roles or not _own(move):
			continue
		try:
			if is_transition_condition_satisfied(move, doc):
				return move.action
		except Exception:
			# a condition on something only the saved document has
			continue
	return None


def _own(move) -> bool:
	"""Whether the workflow lets the one who made the document take this step."""
	return bool(move.allow_self_approval) or frappe.session.user == "Administrator"


def _workflow(doctype: str):
	from frappe.model.workflow import get_workflow_name

	return get_workflow(doctype) if get_workflow_name(doctype) else None


def advance(doc):
	"""Take the saved document its next step."""
	workflow = _workflow(doc.doctype)
	if not workflow:
		doc.check_permission("submit")
		doc.submit()
		return
	from frappe.model.workflow import apply_workflow

	moves = [move for move in get_transitions(doc, workflow) if _own(move)]
	if not moves:
		frappe.throw(_("You can only save this as a draft. The office takes it from there."))
	apply_workflow(doc, moves[0].action)
	doc.reload()


def state_of(doc) -> str | None:
	workflow = _workflow(doc.doctype)
	return doc.get(workflow.workflow_state_field) if workflow else None
