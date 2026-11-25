"""Today screen API for the Sales One app. The work is in sales_one/today.py."""

import frappe
from frappe import _
from frappe.utils import getdate, nowdate

from sales_one import access, attendance, today

RECORD_FIELDS = {
	"CRM Deal": [
		"name",
		"status",
		"organization",
		"lead_name",
		"deal_value",
		"currency",
		"mobile_no",
		"email",
		"deal_owner",
		"modified",
		"expected_closure_date",
	],
	"CRM Lead": [
		"name",
		"status",
		"lead_name",
		"organization",
		"mobile_no",
		"email",
		"lead_owner",
		"modified",
		"source",
	],
}


@frappe.whitelist(methods=["GET"])
def get_today() -> dict:
	attendance.require_started_day()
	return today.get(frappe.session.user)


@frappe.whitelist(methods=["POST"])
def complete_task(task: str | int) -> dict:
	doc = _own_task(task)
	doc.status = "Done"
	doc.save()
	return today.tasks(frappe.session.user)


@frappe.whitelist(methods=["POST"])
def move_task(task: str | int, due_date: str) -> dict:
	day = getdate(due_date)
	if day < getdate(nowdate()):
		frappe.throw(
			_("Pick today or a later day for the follow-up, not {0}.").format(frappe.format(day, "Date"))
		)
	doc = _own_task(task)
	# keep the time of day the task had, if any
	time = doc.due_date and frappe.utils.get_datetime(doc.due_date).time()
	doc.due_date = frappe.utils.get_datetime(f"{day} {time or '10:00:00'}")
	doc.save()
	return today.tasks(frappe.session.user)


@frappe.whitelist(methods=["GET"])
def get_record(doctype: str, name: str) -> dict:
	"""The quick view of a deal or lead: its details and open follow-ups."""
	attendance.require_started_day()
	if doctype not in RECORD_FIELDS:
		frappe.throw(_("Sales One can show only deals and leads here, not {0}.").format(doctype))
	doc = frappe.get_doc(doctype, name)
	doc.check_permission("read")
	record = {field: doc.get(field) for field in RECORD_FIELDS[doctype]}
	record["doctype"] = doctype
	record["title"] = today.record_titles([(doctype, name)]).get((doctype, name), name)
	record["tasks"] = frappe.get_list(
		"CRM Task",
		filters={"reference_doctype": doctype, "reference_docname": name, "status": ["in", today.OPEN_TASK]},
		fields=["name", "title", "status", "due_date", "assigned_to"],
		order_by="due_date asc",
		limit_page_length=10,
	)
	return record


def _own_task(task: str | int):
	"""A task the user may change from Today: their own, or any task for a manager."""
	attendance.require_started_day()
	doc = frappe.get_doc("CRM Task", task)
	doc.check_permission("write")
	if doc.assigned_to != frappe.session.user and not access.is_manager():
		frappe.throw(
			_("Task {0} is assigned to {1}, so only they or a manager can change it.").format(
				task, doc.assigned_to or _("nobody")
			)
		)
	return doc
