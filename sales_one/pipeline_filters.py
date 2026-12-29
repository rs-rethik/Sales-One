"""The Pipeline's own filters: which fields can be filtered, how, and the choices each one offers.

A filter is ``[field, operator, value]``; a pick field takes several values, any of which will do. The fields are the ones named here and nothing else, so a
caller can't ask about a field Sales One doesn't show. The query they are added to is already held to
the user's scope (sales_one/scope.py)."""

import frappe
from frappe import _
from frappe.query_builder.functions import Coalesce
from frappe.utils import add_days, flt, getdate
from frappe.utils.data import get_timespan_date_range

from sales_one import scope
from sales_one.activity import DEAL, LEAD
from sales_one.deal_value import in_base

MAX_FILTERS = 10
MAX_VALUES = 100
# field: (label, kind)
FIELDS = {
	DEAL: {
		"status": ("Stage", "pick"),
		"deal_owner": ("Owner", "pick"),
		"organization": ("Customer", "text"),
		"lead_name": ("Contact", "text"),
		"territory": ("Territory", "pick"),
		"source": ("Source", "pick"),
		"industry": ("Industry", "pick"),
		"deal_value": ("Value", "number"),
		"expected_closure_date": ("Closing date", "date"),
		"creation": ("Created", "date"),
		"modified": ("Last updated", "date"),
	},
	LEAD: {
		"status": ("Status", "pick"),
		"lead_owner": ("Owner", "pick"),
		"lead_name": ("Name", "text"),
		"organization": ("Company", "text"),
		"territory": ("Territory", "pick"),
		"source": ("Source", "pick"),
		"lead_temperature": ("Temperature", "pick"),
		"industry": ("Industry", "pick"),
		"creation": ("Created", "date"),
		"modified": ("Last updated", "date"),
	},
}
OPERATORS = {
	"pick": ("is", "is not", "set", "not set"),
	"text": ("contains", "set", "not set"),
	"number": (">=", "<=", "set", "not set"),
	"date": ("within", ">=", "<=", "set", "not set"),
}
TIMESPANS = (
	"today",
	"yesterday",
	"tomorrow",
	"this week",
	"last week",
	"next week",
	"this month",
	"last month",
	"next month",
	"this quarter",
	"last quarter",
	"this year",
	"last year",
)


def options(doctype: str) -> list[dict]:
	"""The fields with their operators, and for a pick field the values found on the records the user
	reaches: a name they can't open is never offered."""
	meta = frappe.get_meta(doctype)
	fields = []
	for name, (label, kind) in FIELDS[doctype].items():
		if name not in ("creation", "modified") and not meta.has_field(name):
			continue
		field = {"field": name, "label": _(label), "kind": kind, "operators": OPERATORS[kind]}
		if kind == "pick":
			field["options"] = _choices(doctype, name)
		fields.append(field)
	return fields


def _choices(doctype: str, field: str) -> list[dict]:
	found, table = scope.query(doctype, [field])
	values = found.distinct().where(Coalesce(table[field], "") != "").run(pluck=True)
	if field == "status":
		order = frappe.get_all(f"{doctype} Status", pluck="name", order_by="position asc, creation asc")
		return [{"value": value, "label": value} for value in order if value in values]
	names = full_names(values) if field == scope.OWNER[doctype] else {}
	choices = [{"value": value, "label": names.get(value) or value} for value in values]
	return sorted(choices, key=lambda choice: choice["label"].lower())


def full_names(users) -> dict:
	users = [user for user in users if user]
	if not users:
		return {}
	return dict(
		frappe.get_all("User", filters={"name": ["in", users]}, fields=["name", "full_name"], as_list=True)
	)


def parse(doctype: str, filters: str | list | None) -> list:
	"""The filters as asked, checked: known fields, an operator that fits, and a value where one is
	needed."""
	filters = frappe.parse_json(filters) if filters else []
	if not isinstance(filters, list) or len(filters) > MAX_FILTERS:
		frappe.throw(_("Use at most {0} filters.").format(MAX_FILTERS))
	return [_checked(doctype, row) for row in filters]


def _checked(doctype: str, row) -> tuple:
	field, operator, value = row if isinstance(row, list) and len(row) == 3 else (None, None, None)
	known = FIELDS[doctype].get(field) if isinstance(field, str) else None
	if not known or operator not in OPERATORS[known[1]]:
		frappe.throw(_("That filter can't be used here. Remove it and try again."))
	label, kind = known
	if operator in ("set", "not set"):
		return field, operator, None
	if kind == "pick":
		return field, operator, _picked(value, label)
	value = str(value if value is not None else "").strip()
	if not value or (operator == "within" and value not in TIMESPANS):
		frappe.throw(_("Pick a value for the {0} filter.").format(_(label)))
	if kind == "number":
		value = flt(value)
	elif kind == "date" and operator != "within":
		value = _day(value, label)
	return field, operator, value


def _picked(value, label: str) -> list[str]:
	values = value if isinstance(value, list) else [value]
	if not all(isinstance(one, str) and one.strip() for one in values) or not 0 < len(values) <= MAX_VALUES:
		frappe.throw(_("Pick a value for the {0} filter.").format(_(label)))
	return values


def _day(value: str, label: str):
	try:
		return getdate(value)
	except Exception:
		frappe.throw(_("Pick a date for the {0} filter.").format(_(label)))


def apply(found, table, doctype: str, filters: str | list | None):
	"""The query with every filter added (a record must pass them all)."""
	for field, operator, value in parse(doctype, filters):
		# a value is asked for in rupees, whatever currency the deal is in
		column = in_base(table) if field == "deal_value" else table[field]
		found = found.where(_condition(column, FIELDS[doctype][field][1], operator, value))
	return found


def _condition(column, kind: str, operator: str, value):
	if operator in ("set", "not set"):
		if kind == "date":
			return column.isnotnull() if operator == "set" else column.isnull()
		empty = 0 if kind == "number" else ""
		filled = Coalesce(column, empty)
		return filled != empty if operator == "set" else filled == empty
	if operator == "is":
		return column.isin(value)
	if operator == "is not":
		return Coalesce(column, "").notin(value)
	if operator == "contains":
		return column.like(f"%{value}%")
	if kind == "number":
		return Coalesce(column, 0) >= value if operator == ">=" else Coalesce(column, 0) <= value
	# a day is whole: "up to 5 Jan" takes in all of that day on a field that also holds the time
	if operator == "within":
		first, last = get_timespan_date_range(value)
		return (column >= getdate(first)) & (column < add_days(getdate(last), 1))
	return column >= value if operator == ">=" else column < add_days(value, 1)
