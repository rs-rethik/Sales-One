"""Pipeline and record screens' API for the Sales One app. The work is in sales_one/pipeline.py and
sales_one/record.py."""

import frappe

from sales_one import (
	access,
	assignment,
	deal_edit,
	lead_edit,
	order_flow,
	pipeline,
	pipeline_filters,
	pipeline_table,
	record,
	record_email,
	record_files,
	scope,
	stage,
	today,
)
from sales_one.activity import DEAL, LEAD

VIEWS = ("open", "won", "lost")


@frappe.whitelist(methods=["GET"])
def get_deals(
	view: str = "open",
	text: str | None = None,
	reach: str = "mine",
	owner: str | None = None,
	filters: str | None = None,
) -> dict:
	access.require_user()
	frappe.has_permission(DEAL, "read", throw=True)
	if view not in VIEWS:
		frappe.throw(frappe._("Pick one of {0}, not {1}.").format(", ".join(VIEWS), view))
	return pipeline.deals(frappe.session.user, view, text, reach, owner, filters)


@frappe.whitelist(methods=["GET"])
def get_leads(
	text: str | None = None,
	reach: str = "mine",
	owner: str | None = None,
	view: str = "open",
	filters: str | None = None,
) -> dict:
	"""The open, converted or lost leads the user reaches: a column per status, a page of each."""
	access.require_user()
	frappe.has_permission(LEAD, "read", throw=True)
	return pipeline.LeadList(frappe.session.user, view, text, reach, owner, filters).board()


@frappe.whitelist(methods=["GET"])
def get_more_leads(
	start: int,
	stage: str | None = None,
	text: str | None = None,
	reach: str = "mine",
	owner: str | None = None,
	view: str = "open",
	filters: str | None = None,
) -> list[dict]:
	"""The next leads of one status column, after the ``start`` already on the screen."""
	access.require_user()
	frappe.has_permission(LEAD, "read", throw=True)
	return pipeline.LeadList(frappe.session.user, view, text, reach, owner, filters).more(stage, start)


@frappe.whitelist(methods=["GET"])
def get_table(
	doctype: str,
	view: str = "open",
	text: str | None = None,
	reach: str = "mine",
	filters: str | None = None,
	sort: str = "modified",
	descending: bool = True,
	start: int = 0,
	limit: int = 0,
) -> dict:
	"""A page of the Pipeline's List view, with the count and value of the whole list."""
	return _table(doctype, view, text, reach, filters).page(sort, descending, start, limit)


@frappe.whitelist(methods=["GET"])
def get_report(
	doctype: str,
	view: str = "open",
	text: str | None = None,
	reach: str = "mine",
	filters: str | None = None,
	group_by: str = "status",
) -> dict:
	"""The Pipeline's Report view: the list added up by one field."""
	return _table(doctype, view, text, reach, filters).report(group_by)


@frappe.whitelist(methods=["GET"])
def get_filter_fields(doctype: str) -> list[dict]:
	"""What the Pipeline can be filtered by, with the choices the user has."""
	_require_list(doctype)
	return pipeline_filters.options(doctype)


def _table(doctype, view, text, reach, filters):
	_require_list(doctype)
	return pipeline_table.PipelineTable(doctype, frappe.session.user, view, text, reach, filters)


def _require_list(doctype: str):
	access.require_user()
	if doctype not in (DEAL, LEAD):
		frappe.throw(frappe._("The Pipeline has only leads and deals."))
	frappe.has_permission(doctype, "read", throw=True)


@frappe.whitelist(methods=["GET"])
def get_counts() -> dict:
	access.require_user()
	user = frappe.session.user
	return {
		**pipeline.counts(user),
		"tasks": today.due_count(user),
		"approvals": len(order_flow.for_me()),
	}


@frappe.whitelist(methods=["GET"])
def get_record(doctype: str, name: str) -> dict:
	"""A deal or lead with its next step, timeline, quotes and files (record.get checks read access)."""
	access.require_user()
	return record.get(doctype, name)


@frappe.whitelist(methods=["GET"])
def get_email(doctype: str, name: str, email: str) -> dict:
	"""An email of the deal or lead, to read beside it (record_email checks access)."""
	access.require_user()
	return record_email.get(doctype, name, email)


@frappe.whitelist(methods=["GET"])
def open_file(doctype: str, name: str, file: str, thumb: int = 0):
	"""A file of the deal or lead, or its small picture (record_files checks both)."""
	access.require_user()
	record_files.open_file(doctype, name, file, bool(int(thumb)))


@frappe.whitelist(methods=["POST"])
def add_file() -> dict:
	"""The ``method`` of an upload to Frappe's upload_file, which has read the file and calls this. The
	record comes as record_doctype and record_name: with doctype, upload_file would apply CRM's rule."""
	access.require_user()
	form = frappe.form_dict
	return record_files.add(form.record_doctype, form.record_name)


@frappe.whitelist(methods=["POST"])
def move_stage(
	doctype: str, name: str, status: str, lost_reason: str | None = None, lost_notes: str | None = None
) -> dict:
	"""Move a deal or lead to another status (stage.move checks write access)."""
	access.require_user()
	return stage.move(doctype, name, status, lost_reason, lost_notes)


@frappe.whitelist(methods=["GET"])
def get_lead_details(name: str) -> dict:
	"""A lead's details for its edit form (lead_edit.details checks write access)."""
	access.require_user()
	return lead_edit.details(name)


@frappe.whitelist(methods=["POST"])
def update_lead(name: str, values: dict) -> dict:
	"""Change a lead's details (lead_edit.save checks write access)."""
	access.require_user()
	return lead_edit.save(name, values)


@frappe.whitelist(methods=["GET"])
def get_deal_details(name: str) -> dict:
	"""A deal's details for its edit form (deal_edit.details checks write access)."""
	access.require_user()
	return deal_edit.details(name)


@frappe.whitelist(methods=["POST"])
def update_deal(name: str, values: dict) -> dict:
	"""Change a deal's details (deal_edit.save checks write access)."""
	access.require_user()
	return deal_edit.save(name, values)


@frappe.whitelist(methods=["POST"])
def convert_lead(name: str, status: str | None = None) -> dict:
	"""Turn a lead into a deal with CRM's own conversion, then set the lead's status (stage.convert checks
	write access)."""
	access.require_user()
	frappe.has_permission(DEAL, "create", throw=True)
	return stage.convert(name, status)


@frappe.whitelist(methods=["GET"])
def get_assignees() -> list[dict]:
	"""Who the user may give a lead or deal to (nobody, unless they are a Regional Manager or above)."""
	access.require_user()
	return scope.assignees()


@frappe.whitelist(methods=["GET"])
def get_owners(doctype: str) -> list[dict]:
	"""Whose leads or deals a team list can be narrowed to (scope.owners checks read access)."""
	access.require_user()
	return scope.owners(doctype)


@frappe.whitelist(methods=["POST"])
def assign(doctype: str, name: str, owner: str, users: list[str]) -> list[dict]:
	"""Choose the owner of a lead or deal and who else is assigned to it (assignment.assign checks the
	role and the scope). Returns the record's people."""
	access.require_user()
	return assignment.assign(doctype, name, owner, users)
