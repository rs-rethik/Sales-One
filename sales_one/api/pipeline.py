"""Pipeline and record screens' API for the Sales One app. The work is in sales_one/pipeline.py and
sales_one/record.py."""

import frappe

from sales_one import assignment, attendance, pipeline, record, scope, stage
from sales_one.activity import DEAL, LEAD

VIEWS = ("open", "won", "lost")


@frappe.whitelist(methods=["GET"])
def get_deals(
	view: str = "open", text: str | None = None, reach: str = "mine", owner: str | None = None
) -> dict:
	attendance.require_started_day()
	frappe.has_permission(DEAL, "read", throw=True)
	if view not in VIEWS:
		frappe.throw(frappe._("Pick one of {0}, not {1}.").format(", ".join(VIEWS), view))
	return pipeline.deals(frappe.session.user, view, text, reach, owner)


@frappe.whitelist(methods=["GET"])
def get_leads(text: str | None = None, reach: str = "mine", owner: str | None = None) -> dict:
	attendance.require_started_day()
	frappe.has_permission(LEAD, "read", throw=True)
	return pipeline.leads(frappe.session.user, text, reach, owner)


@frappe.whitelist(methods=["GET"])
def get_counts() -> dict:
	attendance.require_started_day()
	return pipeline.counts(frappe.session.user)


@frappe.whitelist(methods=["GET"])
def get_record(doctype: str, name: str) -> dict:
	"""A deal or lead with its next step, timeline, quotes and files (record.get checks read access)."""
	attendance.require_started_day()
	return record.get(doctype, name)


@frappe.whitelist(methods=["POST"])
def move_stage(
	doctype: str, name: str, status: str, lost_reason: str | None = None, lost_notes: str | None = None
) -> dict:
	"""Move a deal or lead to another status (stage.move checks write access)."""
	attendance.require_started_day()
	return stage.move(doctype, name, status, lost_reason, lost_notes)


@frappe.whitelist(methods=["POST"])
def convert_lead(name: str) -> dict:
	"""Turn a lead into a deal with CRM's own conversion (stage.convert checks write access)."""
	attendance.require_started_day()
	frappe.has_permission(DEAL, "create", throw=True)
	return stage.convert(name)


@frappe.whitelist(methods=["GET"])
def get_assignees() -> list[dict]:
	"""Who the user may give a lead or deal to (nobody, unless they are a Regional Manager or above)."""
	attendance.require_started_day()
	return scope.assignees()


@frappe.whitelist(methods=["POST"])
def assign(doctype: str, name: str, owner: str, users: list[str]) -> list[dict]:
	"""Choose the owner of a lead or deal and who else is assigned to it (assignment.assign checks the
	role and the scope). Returns the record's people."""
	attendance.require_started_day()
	return assignment.assign(doctype, name, owner, users)
