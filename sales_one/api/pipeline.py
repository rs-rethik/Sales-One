"""Pipeline and record screens' API for the Sales One app. The work is in sales_one/pipeline.py and
sales_one/record.py."""

import frappe

from sales_one import attendance, pipeline, record
from sales_one.activity import DEAL, LEAD

VIEWS = ("open", "won", "lost")


@frappe.whitelist(methods=["GET"])
def get_deals(view: str = "open", text: str | None = None) -> dict:
	attendance.require_started_day()
	frappe.has_permission(DEAL, "read", throw=True)
	if view not in VIEWS:
		frappe.throw(frappe._("Pick one of {0}, not {1}.").format(", ".join(VIEWS), view))
	return pipeline.deals(frappe.session.user, view, text)


@frappe.whitelist(methods=["GET"])
def get_leads(text: str | None = None) -> dict:
	attendance.require_started_day()
	frappe.has_permission(LEAD, "read", throw=True)
	return pipeline.leads(frappe.session.user, text)


@frappe.whitelist(methods=["GET"])
def get_counts() -> dict:
	attendance.require_started_day()
	return pipeline.counts(frappe.session.user)


@frappe.whitelist(methods=["GET"])
def get_record(doctype: str, name: str) -> dict:
	"""A deal or lead with its next step, timeline, quotes and files (record.get checks read access)."""
	attendance.require_started_day()
	return record.get(doctype, name)
