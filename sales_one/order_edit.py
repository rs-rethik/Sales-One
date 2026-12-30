"""Changing a Sales Order that is still a draft: its delivery date, terms, contact, and its items'
quantities and rates.

Who may do it is ERPNext's answer: write permission on the order and, where the site has a workflow, the
role that edits the order's state. Frappe checks that role only in Desk's own form, so it is checked here.
A submitted order stays as it is: changing one is the office's work in ERPNext (Update Items)."""

import frappe
from frappe import _
from frappe.model import get_permitted_fields
from frappe.utils import cint, cstr, flt, getdate

from sales_one import create, deal_capture, products, selling, stock
from sales_one.documents import SALES_ORDER, deal_field

CONTACT = selling.CONTACT
TEAM = selling.TEAM
# what the form offers, in its order, where the site has the field and the user may write it
FIELDS = (
	CONTACT,
	"po_no",
	"po_date",
	"payment_terms",
	"delivery_terms",
	"delivery_to",
	"transporter_name",
)
# how a rate came about, which would win over a rate typed here
PRICING = ("margin_rate_or_amount", "rate_with_margin", "discount_percentage", "discount_amount")


def locked(doc) -> str:
	"""Why the user can't change the order here; empty when they can."""
	if doc.docstatus.is_cancelled():
		return _("A cancelled order can't be edited.")
	if doc.docstatus.is_submitted():
		return _("A submitted order can't be edited here. Ask the office to change it in ERPNext.")
	if not doc.has_permission("write"):
		return _("You don't have permission to edit sales orders.")
	workflow = selling._workflow(SALES_ORDER)
	if not workflow or not workflow.states:
		return ""
	state = doc.get(workflow.workflow_state_field) or workflow.states[0].state
	editors = [row.allow_edit for row in workflow.states if row.state == state]
	roles = frappe.get_roles()
	if any(not role or role in roles for role in editors):
		return ""
	return _("While the order is “{0}”, only {1} can edit it.").format(
		_(state), " / ".join(_(role) for role in editors) or _("the office")
	)


def _editable(name: str, modified: str | None = None, lock: bool = False):
	doc = frappe.get_doc(SALES_ORDER, name, for_update=lock)
	doc.check_permission("read")
	why = locked(doc)
	if why:
		frappe.throw(why, frappe.PermissionError)
	if modified and cstr(doc.modified) != cstr(modified):
		frappe.throw(_("Someone changed this order after you opened it. Open it again to see their changes."))
	return doc


# --- what the form starts with ----------------------------------------------------------------------


def start(name: str) -> dict:
	doc = _editable(name)
	deal = _deal_of(doc)
	return {
		"name": doc.name,
		"modified": cstr(doc.modified),
		"customer": doc.customer,
		"customer_name": doc.customer_name,
		"currency": doc.currency,
		"delivery_date": doc.delivery_date,
		"fields": _fields(doc),
		"lines": _lines(doc),
		# an order made from a deal keeps the deal's items
		"deal": selling._deal_rule(deal) if deal else None,
	}


def _deal_of(doc):
	field = deal_field(SALES_ORDER)
	return selling._deal(doc.get(field)) if field else None


def _fields(doc) -> list[dict]:
	allowed = set(get_permitted_fields(SALES_ORDER, permission_type="write"))
	rows = []
	for name in FIELDS:
		field = doc.meta.get_field(name)
		if not field or field.read_only or field.hidden or name not in allowed:
			continue
		options = selling._choices(field, doc.customer, doc)
		value = cstr(doc.get(name))
		known = [option["value"] if isinstance(option, dict) else option for option in options or []]
		if options is not None and value and value not in known:
			# the order's own value stays a choice
			options = [value, *options]
		rows.append(
			{
				"fieldname": name,
				"label": _(field.label),
				"type": field.fieldtype,
				"options": options,
				"value": value,
				"required": bool(cint(field.reqd)),
			}
		)
	gone = _gone_people(doc)
	if gone:
		rows.insert(
			0,
			{
				"fieldname": TEAM,
				"label": _("Sales Person"),
				"type": "Link",
				"options": selling.sales_people(),
				"value": "",
				"required": True,
				"hint": _(
					"{0} can't be used any more: disabled or a group in ERPNext. Pick who sold it."
				).format(", ".join(gone)),
			},
		)
	return rows


def _gone_people(doc) -> list[str]:
	"""The order's sales people ERPNext now refuses: with one of them no change can be saved."""
	people = [row.sales_person for row in doc.get(TEAM) or [] if row.sales_person]
	usable = selling._usable(set(people))
	return [person for person in people if person not in usable]


def _shown(doc) -> list:
	"""The lines the form changes: a free item is added and taken away by its pricing rule."""
	return [row for row in doc.items if not row.get("is_free_item")]


def _lines(doc) -> list[dict]:
	rows = _shown(doc)
	codes = [row.item_code for row in rows]
	looks = products._looks(stock.lines_for(codes))
	billed = deal_capture._last_billed(doc.customer, codes)
	return [
		{
			"item_code": row.item_code,
			"item_name": row.item_name,
			**looks.get(row.item_code, {}),
			"row": row.name,
			"uom": row.uom,
			"qty": row.qty,
			"rate": row.rate,
			"last_billed": billed.get(row.item_code),
		}
		for row in rows
	]


# --- saving -----------------------------------------------------------------------------------------


def totals(name: str, values: dict) -> dict:
	"""The order's taxes and totals with the form's lines. Nothing is saved."""
	doc = _editable(name)
	_change_lines(doc, _checked(values).get("items"))
	if _gone_people(doc):
		# the team changes no total, and ERPNext stops at it
		doc.set(TEAM, [])
	doc.run_method("calculate_taxes_and_totals")
	return selling.summary(doc)


def save(name: str, values: dict) -> dict:
	"""``values``: ``modified`` as the form got it, and only what changed of ``delivery_date``, ``fields``
	and ``items`` (all the lines, each with its ``row`` unless it is new)."""
	values = _checked(values)
	doc = _editable(name, values.get("modified"), lock=True)
	typed = {}
	if values.get("items") is not None:
		typed = _change_lines(doc, values["items"])
		_check_deal(doc)
	if values.get("delivery_date"):
		_change_delivery(doc, values["delivery_date"])
	_change_fields(doc, values.get("fields"))
	if _gone_people(doc):
		frappe.throw(_("Fill in {0}.").format(_("Sales Person")))
	doc.save()
	if typed:
		# again: saving may add a free item, and the refusal takes the change back
		_check_deal(doc)
		_check_rates(doc, typed)
	return {"name": doc.name, "modified": cstr(doc.modified)}


def _checked(values) -> dict:
	if not isinstance(values, dict):
		frappe.throw(_("The changes didn't arrive whole. Try again."))
	return values


def _check_deal(doc):
	deal = _deal_of(doc)
	if deal:
		selling.check_deal(doc, deal.name)


def _change_fields(doc, values):
	if not isinstance(values, dict) or not values:
		return
	fields = {field["fieldname"]: field for field in _fields(doc)}
	for name, value in values.items():
		field = fields.get(name)
		if not field:
			frappe.throw(_("{0} can't be changed here.").format(name))
		value = cstr(value).strip()[:500]
		if not value and field["required"]:
			frappe.throw(_("Fill in {0}.").format(field["label"]))
		options = field["options"]
		known = [option["value"] if isinstance(option, dict) else option for option in options or []]
		if value and options is not None and value not in known:
			frappe.throw(_("{0} can't be used as the {1} here. Pick another.").format(value, field["label"]))
		if name == TEAM:
			doc.set(TEAM, [{"sales_person": value, "allocated_percentage": 100}])
		elif name == CONTACT and value:
			selling.set_contact(doc, value)
		else:
			doc.set(name, value or None)


def _change_delivery(doc, value):
	"""The order's date goes on every line, as in ERPNext's own form."""
	day = getdate(value)
	if day == getdate(doc.delivery_date):
		return
	create._future_date(day, _("Delivery date"))
	doc.delivery_date = day
	for row in doc.items:
		row.delivery_date = day


def _change_lines(doc, rows) -> dict:
	"""Put the form's lines on the order. Returns the rates typed, by the line's place."""
	lines = create._lines(rows)
	own = {row.name: row for row in _shown(doc)}
	kept, added, typed = set(), [], {}
	for line, asked in zip(lines, rows, strict=True):
		name = asked.get("row")
		if not name:
			added.append(line)
			continue
		row = own.get(name)
		if not row or name in kept or row.item_code != line["item_code"]:
			frappe.throw(_("The items changed after you opened the order. Open it again."))
		kept.add(name)
		row.qty = line["qty"]
		if line["rate"] is not None and flt(line["rate"], row.precision("rate")) != flt(row.rate):
			_set_rate(row, line["rate"])
			typed[row.name] = line["rate"]
	gone = own.keys() - kept
	if (added or gone) and _deal_of(doc) and selling._rules():
		frappe.throw(_("The order was made from a deal and keeps the deal's items."))
	if gone:
		doc.set("items", [row for row in doc.items if row.name not in gone])
	if added:
		_add_lines(doc, added)
	return typed


def _set_rate(row, rate: float):
	row.rate = rate
	row.margin_type = None
	for field in PRICING:
		if row.meta.has_field(field):
			row.set(field, 0)


def _add_lines(doc, lines: list[dict]):
	new = [
		doc.append(
			"items",
			{"item_code": line["item_code"], "qty": line["qty"], "delivery_date": doc.delivery_date},
		)
		for line in lines
	]
	doc.run_method("set_missing_values")
	for row, line in zip(new, lines, strict=True):
		if line["rate"] is not None:
			row.rate = line["rate"]
	create._fill_warehouses(doc)


def _check_rates(doc, typed: dict):
	for row in doc.items:
		if row.name in typed and abs(flt(row.rate) - flt(typed[row.name])) > 0.01:
			frappe.throw(
				_("A pricing rule sets the rate of {0} to {1}. It can't be changed here.").format(
					row.item_name or row.item_code, row.get_formatted("rate")
				)
			)
