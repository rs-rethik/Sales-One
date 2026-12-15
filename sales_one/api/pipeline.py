"""The Leads page and the lead page's API for the Sales One app. The work is in sales_one/leads.py and
sales_one/record.py."""

import frappe

from sales_one import access, leads, record
from sales_one.activity import LEAD


@frappe.whitelist(methods=["GET"])
def get_record(doctype: str, name: str) -> dict:
	"""A lead with its timeline, products and files (record.get checks read access)."""
	access.require_user()
	return record.get(doctype, name)


@frappe.whitelist(methods=["GET"])
def get_leads(view: str = "mine", text: str | None = None, start: int = 0) -> dict:
	"""The leads the user reaches, newest first (scope.query checks read access)."""
	access.require_user()
	frappe.has_permission(LEAD, "read", throw=True)
	if view not in leads.VIEWS:
		frappe.throw(frappe._("Pick one of {0}, not {1}.").format(", ".join(leads.VIEWS), view))
	return leads.lead_list(view, text, max(int(start), 0))
