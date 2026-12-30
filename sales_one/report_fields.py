"""What a report can be built from by hand: the kinds of record, their fields, and a field's values."""

import frappe
from frappe import _
from frappe.permissions import get_doctypes_with_read

from sales_one.report_recipe import KINDS, OPERATORS, STANDARD, TABLES, Source, _docfield, _doctype, permitted
from sales_one.report_run import Report

# the ones a sales person asks about, first in the list
FIRST = ("CRM Deal", "CRM Lead", "Quotation", "Sales Order", "Sales Invoice", "Customer", "Item")
MAX_CHOICES = 300


def doctypes(user: str) -> list[dict]:
	"""The kinds of record the user may read, each {value, label}."""
	names = frappe.get_all(
		"DocType",
		filters={
			"name": ["in", get_doctypes_with_read(user) or [""]],
			"istable": 0,
			"issingle": 0,
			"is_virtual": 0,
		},
		pluck="name",
	)
	place = {name: at for at, name in enumerate(FIRST)}
	names = sorted((n for n in names if n != "User"), key=lambda n: (place.get(n, len(place)), _(n).lower()))
	return [{"value": name, "label": _(name)} for name in names]


def fields(doctype: str, user: str, path: str = "") -> list[dict]:
	"""The fields of the records, or with ``path`` of what that link or table of lines leads to. One with
	``opens`` leads further: "record" (a link) or "lines"."""
	_doctype(doctype, user)
	target, parent = doctype, None
	for place, step in enumerate(path.split(".") if path else []):
		df = _docfield(target, step, user, parent)
		if df.fieldtype not in (*TABLES, "Link") or (df.fieldtype in TABLES and place):
			frappe.throw(_("{0} doesn't lead to other fields.").format(path))
		target, parent = df.options, target if df.fieldtype in TABLES else None
	allowed = permitted(target, user, parent)
	before = f"{path}." if path else ""
	found = []
	for df in frappe.get_meta(target).fields:
		if df.fieldtype in TABLES and not path and not df.hidden:
			found.append(
				{"value": before + df.fieldname, "label": _(df.label), "kind": None, "opens": "lines"}
			)
		elif df.fieldname in allowed and df.fieldtype in KINDS and not df.hidden and not df.is_virtual:
			found.append(_field(before, df.fieldname, df.label, df.fieldtype, df.options, user))
	for name, (label, fieldtype, options) in STANDARD.items():
		if name in allowed and (name != "docstatus" or frappe.get_meta(target).is_submittable):
			found.append(_field(before, name, label, fieldtype, options, user))
	return found


def _field(before: str, name: str, label: str | None, fieldtype: str, options: str | None, user: str) -> dict:
	kind = "docstatus" if name == "docstatus" else KINDS[fieldtype]
	linked = fieldtype == "Link" and options != "User" and frappe.has_permission(options, "read", user=user)
	return {
		"value": before + name,
		"label": _(label or name),
		"kind": kind,
		"operators": OPERATORS[kind],
		"person": options == "User",
		"opens": "record" if linked else None,
	}


def described(doctype: str, user: str, texts: list) -> dict:
	"""What each field or formula is, for changing a report that is already made."""
	_doctype(doctype, user)
	found = {}
	for text in texts[:50]:
		value = Source(doctype, user).value(text)
		found[text] = {
			"label": value.label or text,
			"kind": value.kind,
			"operators": OPERATORS[value.kind],
			"person": value.options == "User",
		}
	return found


def choices(doctype: str, path: str, user: str) -> list[dict]:
	"""The values a field has on the records the user reaches: a name they can't open is never offered."""
	report = Report(
		{"doctype": doctype, "columns": [path, {"value": "count()"}], "sort": {"column": 1, "descending": 1}},
		user,
	)
	return report.choices(MAX_CHOICES)
