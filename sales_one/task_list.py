"""The Tasks page: every follow-up of the user, or of the team they see on Team, soonest first.

Whose tasks a user sees is ``team.members``, as on Team and Home's numbers. A task's deal or lead is named
only when the user reaches it (sales_one/scope.py)."""

import frappe
from frappe import _
from frappe.query_builder import Case, Order
from frappe.query_builder.functions import Count, Sum
from frappe.utils import add_days, cint, get_datetime, nowdate

from sales_one import access, scope, team
from sales_one.attention import SPEC
from sales_one.paging import page_length
from sales_one.today import OPEN_TASK

PAGE = 50
VIEWS = ("open", "overdue", "today", "upcoming", "done")
REACHES = ("mine", "team")
FIELDS = (
	"name",
	"title",
	"status",
	"priority",
	"due_date",
	"modified",
	"assigned_to",
	"reference_doctype",
	"reference_docname",
)


def page(
	user: str,
	view: str = "open",
	reach: str = "mine",
	text: str | None = None,
	person: str | None = None,
	start: int = 0,
	limit: int = 0,
) -> dict:
	"""``limit`` tasks (or ``PAGE``) after ``start``, how many each view has, and for a team its people with their
	overdue tasks. ``person``: only that teammate's."""
	if view not in VIEWS:
		frappe.throw(_("Pick one of {0}, not {1}.").format(", ".join(VIEWS), view))
	if reach not in REACHES:
		frappe.throw(_("Pick one of {0}, not {1}.").format(", ".join(REACHES), reach))
	frappe.has_permission("CRM Task", "read", throw=True)
	people = _people(user) if reach == "team" else {user: None}
	if person and person not in people:
		frappe.throw(_("{0} isn't in your team.").format(person), frappe.PermissionError)

	task = frappe.qb.DocType("CRM Task")
	views = _views(task)
	asked = task.assigned_to.isin([person] if person else list(people))
	if text and text.strip():
		asked &= _matches(task, text.strip())
	counts = (
		frappe.qb.from_(task)
		.select(*[Sum(Case().when(views[name], 1).else_(0)).as_(name) for name in VIEWS])
		.where(asked)
		.run(as_dict=True)[0]
	)
	rows = frappe.qb.from_(task).select(*[task[field] for field in FIELDS]).where(asked & views[view])
	if view == "done":
		rows = rows.orderby(task.modified, order=Order.desc)
	else:
		# a task without a date comes last
		rows = rows.orderby(task.due_date.isnull()).orderby(task.due_date)
	rows = (
		rows.orderby(task.name).limit(page_length(limit, PAGE)).offset(max(cint(start), 0)).run(as_dict=True)
	)
	_describe(rows, user)
	return {
		"rows": rows,
		"counts": {name: cint(counts[name]) for name in VIEWS},
		"people": _with_overdue(people) if reach == "team" else [],
	}


def _views(task) -> dict:
	today = get_datetime(nowdate())
	tomorrow = add_days(today, 1)
	still_open = task.status.isin(OPEN_TASK)
	return {
		"open": still_open,
		"overdue": still_open & (task.due_date < today),
		"today": still_open & (task.due_date >= today) & (task.due_date < tomorrow),
		"upcoming": still_open & ((task.due_date >= tomorrow) | task.due_date.isnull()),
		"done": task.status == "Done",
	}


def _people(user: str) -> dict:
	"""{user: full name} of the enabled people whose tasks this user sees, their own included."""
	return dict(
		frappe.get_all(
			"User",
			filters={"name": ["in", [user, *team.members(user)]], "enabled": 1},
			fields=["name", "full_name"],
			order_by="full_name asc",
			as_list=True,
		)
	)


def _with_overdue(people: dict) -> list[dict]:
	task = frappe.qb.DocType("CRM Task")
	overdue = dict(
		frappe.qb.from_(task)
		.select(task.assigned_to, Count(task.name))
		.where(task.assigned_to.isin(list(people)) & _views(task)["overdue"])
		.groupby(task.assigned_to)
		.run()
	)
	return [
		{"name": name, "full_name": full_name or name, "overdue": overdue.get(name, 0)}
		for name, full_name in people.items()
	]


def _matches(task, text: str):
	"""The words are in the task, or in the name of its deal or lead."""
	pattern = f"%{text}%"
	found = task.title.like(pattern)
	for doctype, spec in SPEC.items():
		if not frappe.has_permission(doctype, "read"):
			continue
		records, table = scope.query(doctype, ["name"])
		named = table.name.like(pattern)
		for field in spec["title"]:
			named |= table[field].like(pattern)
		found |= (task.reference_doctype == doctype) & task.reference_docname.isin(records.where(named))
	return found


def _describe(rows: list, user: str):
	"""What each task is for, whose it is, and whether this user may change it (api/today.py)."""
	if not rows:
		return
	today = get_datetime(nowdate())
	records = _records(rows)
	names = dict(
		frappe.get_all(
			"User",
			filters={"name": ["in", list({row.assigned_to for row in rows})]},
			fields=["name", "full_name"],
			as_list=True,
		)
	)
	changeable = {row.name for row in rows if row.assigned_to == user}
	if access.is_manager(user):
		changeable |= set(
			frappe.get_list(
				"CRM Task",
				filters={"name": ["in", [row.name for row in rows]]},
				pluck="name",
				limit_page_length=0,
			)
		)
	for row in rows:
		record = records.get((row.reference_doctype, row.reference_docname)) or {}
		row.reference_title, row.mobile_no = record.get("title"), record.get("mobile_no")
		row.assigned_name = names.get(row.assigned_to) or row.assigned_to
		row.overdue = bool(row.status in OPEN_TASK and row.due_date and row.due_date < today)
		row.can_change = row.name in changeable


def _records(rows: list) -> dict:
	"""{(doctype, name): {title, mobile_no}} of the deals and leads the user reaches."""
	found = {}
	for doctype, spec in SPEC.items():
		names = {row.reference_docname for row in rows if row.reference_doctype == doctype}
		if not names or not frappe.has_permission(doctype, "read"):
			continue
		records, table = scope.query(doctype, ["name", "mobile_no", *spec["title"]])
		for record in records.where(table.name.isin(list(names))).run(as_dict=True):
			title = next((record.get(f) for f in spec["title"] if record.get(f)), record.name)
			found[(doctype, record.name)] = {"title": title, "mobile_no": record.mobile_no}
	return found
