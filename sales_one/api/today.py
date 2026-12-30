"""Today screen API for the Sales One app. The work is in sales_one/today.py."""

import frappe
from frappe import _
from frappe.utils import add_days, get_datetime, getdate, nowdate

from sales_one import access, assignment, scope, stage, task_list, today
from sales_one.activity import LEAD
from sales_one.attention import SPEC
from sales_one.record import linked_chat

# overdue tasks moved to tomorrow in one go, at most
MAX_MOVED = 50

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
		"probability",
		"source",
		"territory",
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
		"territory",
	],
}


@frappe.whitelist(methods=["GET"])
def get_today() -> dict:
	access.require_user()
	return today.get(frappe.session.user)


@frappe.whitelist(methods=["GET"])
def get_tasks(
	view: str = "open",
	reach: str = "mine",
	text: str | None = None,
	person: str | None = None,
	start: int = 0,
	limit: int = 0,
) -> dict:
	"""The Tasks page (sales_one/task_list.py)."""
	access.require_user()
	return task_list.page(frappe.session.user, view, reach, text, person, start, limit)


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


@frappe.whitelist(methods=["POST"])
def move_overdue_to_tomorrow() -> dict:
	"""Moves the user's overdue open tasks to tomorrow, each keeping its time of day. Saved one by one so
	CRM's task hooks run; bounded to MAX_MOVED."""
	access.require_user()
	tomorrow = add_days(nowdate(), 1)
	overdue = frappe.get_list(
		"CRM Task",
		filters={
			"assigned_to": frappe.session.user,
			"status": ["in", today.OPEN_TASK],
			"due_date": today.before(get_datetime(nowdate())),
		},
		pluck="name",
		order_by="due_date asc",
		limit_page_length=MAX_MOVED,
	)
	for name in overdue:
		doc = _own_task(name)
		time = doc.due_date and get_datetime(doc.due_date).time()
		doc.due_date = get_datetime(f"{tomorrow} {time or '10:00:00'}")
		doc.save()
	return today.tasks(frappe.session.user)


@frappe.whitelist(methods=["GET"])
def get_record(doctype: str, name: str) -> dict:
	"""The quick view of a deal or lead: its details, who works on it and open follow-ups."""
	access.require_user()
	if doctype not in RECORD_FIELDS:
		frappe.throw(_("Sales One can show only deals and leads here, not {0}.").format(doctype))
	doc = scope.doc(doctype, name)
	record = {field: doc.get(field) for field in RECORD_FIELDS[doctype]}
	record["doctype"] = doctype
	# from the record itself: CRM's list permission would hide the title of a teammate's record
	record["title"] = next((doc.get(f) for f in SPEC[doctype]["title"] if doc.get(f)), None) or name
	record["tasks"] = frappe.get_list(
		"CRM Task",
		filters={"reference_doctype": doctype, "reference_docname": name, "status": ["in", today.OPEN_TASK]},
		fields=["name", "title", "status", "due_date", "assigned_to"],
		order_by="due_date asc",
		limit_page_length=10,
	)
	record["people"] = assignment.people(doctype, name)
	# the contact's WhatsApp chat, for the Message button (opening it checks chat access)
	record["chat"] = linked_chat(doctype, name)
	# the status can be changed from the quick view, as on the full record
	record["can_edit"] = scope.can(doctype, name, "write")
	if record["can_edit"]:
		record["stages"] = stage.stage_names(doctype)
		record["lost_reasons"] = stage.lost_reasons()
	if doctype == LEAD:
		# a Won status makes the lead a deal, in CRM's own code: for the owner or an assignee
		record["deal"] = stage.deal_of(name)
		record["is_mine"] = scope.get().everything or scope.is_mine(doctype, name)
	return record


def _own_task(task: str | int):
	"""A task the user may change from Today: their own, or any task for a manager."""
	access.require_user()
	doc = frappe.get_doc("CRM Task", task)
	doc.check_permission("write")
	if doc.assigned_to != frappe.session.user and not access.is_manager():
		frappe.throw(
			_("Task {0} is assigned to {1}, so only they or a manager can change it.").format(
				task, doc.assigned_to or _("nobody")
			)
		)
	return doc
