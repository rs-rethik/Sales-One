"""A deal's expected closing date. CRM leaves it optional; a site can make it mandatory (Customize
Form, or CRM's forecasting), and then every form here that makes a deal asks for it."""

import frappe
from frappe import _
from frappe.utils import getdate, nowdate

from sales_one.activity import DEAL

FIELD = "expected_closure_date"


def needed() -> bool:
	field = frappe.get_meta(DEAL).get_field(FIELD)
	return bool(field and field.reqd)


def check(value) -> str | None:
	if not value:
		if needed():
			frappe.throw(_("Pick the expected closing date."))
		return None
	if getdate(value) < getdate(nowdate()):
		frappe.throw(
			_("The expected closing date can't be in the past ({0}).").format(frappe.format(value, "Date"))
		)
	return value
