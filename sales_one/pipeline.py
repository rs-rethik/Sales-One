"""The Pipeline screen: the sales person's CRM leads and deals by stage.

Reps see their own records; managers see every record CRM lets them read. Frappe CRM holds the data
and its permissions apply (every list is read with get_list).
"""

import frappe
from frappe.query_builder.functions import Min
from frappe.utils import now_datetime

from sales_one import access
from sales_one.activity import DEAL, LEAD, last_activity
from sales_one.attention import SPEC, no_action_days

OPEN_TYPES = ("Open", "Ongoing", "On Hold")
OPEN_TASK = ("Backlog", "Todo", "In Progress")
CLOSED_LIMIT = 50
OPEN_LIMIT = 300
DEAL_FIELDS = [
	"name",
	"status",
	"organization",
	"lead_name",
	"deal_value",
	"currency",
	"modified",
	"deal_owner",
]
LEAD_FIELDS = [
	"name",
	"status",
	"lead_name",
	"organization",
	"mobile_no",
	"creation",
	"modified",
	"lead_owner",
]


def stages(doctype: str) -> list[dict]:
	"""CRM's statuses for leads or deals, in their order, with their type (Open, Ongoing, Won, Lost...)."""
	return frappe.get_all(
		f"{doctype} Status", fields=["name", "type", "color"], order_by="position asc, creation asc"
	)


def deals(user: str, view: str = "open", text: str | None = None) -> dict:
	"""Open deals as columns per stage, or the latest won or lost deals as one list."""
	all_stages = stages(DEAL)
	types = OPEN_TYPES if view == "open" else (view.title(),)
	wanted = [s for s in all_stages if s.type in types]
	rows = _records(DEAL, user, [s.name for s in wanted], DEAL_FIELDS, text, view == "open")
	_add_follow_up(DEAL, rows)
	columns = [
		{
			"stage": stage.name,
			"type": stage.type,
			"rows": [r for r in rows if r.status == stage.name],
		}
		for stage in wanted
	]
	for column in columns:
		column["count"] = len(column["rows"])
		column["value"] = sum(r.deal_value or 0 for r in column["rows"])
	return {
		"columns": columns,
		"count": len(rows),
		"value": sum(r.deal_value or 0 for r in rows),
		"days": no_action_days()[1],
	}


def leads(user: str, text: str | None = None) -> dict:
	"""Leads not yet converted, grouped by status: open ones first, then on hold."""
	wanted = [s for s in stages(LEAD) if s.type in OPEN_TYPES]
	rows = _records(LEAD, user, [s.name for s in wanted], LEAD_FIELDS, text, True, {"converted": 0})
	_add_follow_up(LEAD, rows)
	groups = [
		{"stage": s.name, "type": s.type, "rows": [r for r in rows if r.status == s.name]} for s in wanted
	]
	return {
		"groups": [g for g in groups if g["rows"]],
		"count": len(rows),
		"days": no_action_days()[0],
	}


def counts(user: str) -> dict:
	"""How many open deals and leads the user has, for the menu badges."""
	result = {}
	for doctype, key in ((DEAL, "deals"), (LEAD, "leads")):
		names = [s.name for s in stages(doctype) if s.type in OPEN_TYPES]
		filters = {"status": ["in", names or [""]], **_mine(doctype, user), **SPEC[doctype]["filters"]}
		result[key] = access.count(doctype, filters)
	return result


def _records(doctype, user, statuses, fields, text, is_open, extra=None) -> list:
	filters = {"status": ["in", statuses or [""]], **_mine(doctype, user), **(extra or {})}
	or_filters = None
	if text and text.strip():
		pattern = f"%{text.strip()}%"
		or_filters = {f: ["like", pattern] for f in ("name", *SPEC[doctype]["title"])}
	rows = frappe.get_list(
		doctype,
		filters=filters,
		or_filters=or_filters,
		fields=fields,
		order_by="modified desc",
		limit_page_length=OPEN_LIMIT if is_open else CLOSED_LIMIT,
	)
	for row in rows:
		row.doctype = doctype
		row.title = next((row.get(f) for f in SPEC[doctype]["title"] if row.get(f)), None) or row.name
	return rows


def _mine(doctype: str, user: str) -> dict:
	"""Reps see their own records; managers everything CRM lets them read."""
	return {} if access.is_manager(user) else {SPEC[doctype]["owner"]: user}


def _add_follow_up(doctype: str, rows: list):
	"""The next open task's due date and the days since the last activity, two queries for all rows."""
	names = [r.name for r in rows]
	if not names:
		return
	task = frappe.qb.DocType("CRM Task")
	next_due = dict(
		frappe.qb.from_(task)
		.select(task.reference_docname, Min(task.due_date))
		.where(
			(task.reference_doctype == doctype)
			& task.reference_docname.isin(names)
			& task.status.isin(OPEN_TASK)
			& task.due_date.isnotnull()
		)
		.groupby(task.reference_docname)
		.run()
	)
	activity = last_activity(doctype, names)
	now = now_datetime()
	for row in rows:
		row.next_due = next_due.get(row.name)
		last = row.modified
		if activity.get(row.name) and activity[row.name] > last:
			last = activity[row.name]
		row.idle_days = (now - last).days
		row.pop("modified", None)
