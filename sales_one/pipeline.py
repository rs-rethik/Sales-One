"""The Pipeline screen: the sales person's CRM leads and deals by stage.

Each list is read through sales_one/scope.py: a Sales Person's own records, their region's, a
Regional Manager's team, or everything for a manager. Frappe CRM holds the data.
"""

import frappe
from frappe import _
from frappe.query_builder import Criterion
from frappe.query_builder.functions import Count, Min
from frappe.utils import cint, now_datetime
from pypika.analytics import RowNumber
from pypika.terms import Field

from sales_one import pipeline_filters, scope
from sales_one.activity import DEAL, LEAD, last_activity
from sales_one.attention import SPEC, no_action_days
from sales_one.deal_value import base_value

OPEN_TYPES = ("Open", "Ongoing", "On Hold")
OPEN_TASK = ("Backlog", "Todo", "In Progress")
CLOSED_LIMIT = 50
OPEN_LIMIT = 300
# leads come a page at a time for each status: a manager reaches every lead in Frappe CRM
PAGE = 50
LEAD_VIEWS = ("open", "converted", "lost")
DEAL_FIELDS = [
	"name",
	"status",
	"organization",
	"lead_name",
	"deal_value",
	"currency",
	"exchange_rate",
	"modified",
	"deal_owner",
	"territory",
	"expected_closure_date",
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
	"territory",
]


def stages(doctype: str) -> list[dict]:
	"""CRM's statuses for leads or deals, in their order, with their type (Open, Ongoing, Won, Lost...)."""
	return frappe.get_all(
		f"{doctype} Status", fields=["name", "type", "color"], order_by="position asc, creation asc"
	)


def deals(
	user: str,
	view: str = "open",
	text: str | None = None,
	reach: str = "mine",
	owner: str | None = None,
	filters: str | None = None,
) -> dict:
	"""Open deals as columns per stage, or the latest won or lost deals as one list. ``owner`` narrows
	the list to one person's deals (Team's "Their deals"), within what the user reaches."""
	all_stages = stages(DEAL)
	types = OPEN_TYPES if view == "open" else (view.title(),)
	wanted = [s for s in all_stages if s.type in types]
	extra = {"deal_owner": owner} if owner else None
	rows = _records(DEAL, user, [s.name for s in wanted], DEAL_FIELDS, text, view == "open", reach, extra, filters)
	_add_follow_up(DEAL, rows)
	for row in rows:
		row.base_value = base_value(row)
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
		column["value"] = sum(r.base_value for r in column["rows"])
	return {
		"columns": columns,
		"count": len(rows),
		"value": sum(r.base_value for r in rows),
		"days": no_action_days()[1],
	}


class LeadList:
	"""One list of the leads a user reaches: the open ones (not yet converted), the lost ones, or the
	converted ones. ``owner`` narrows it to one person's leads, within what the user reaches."""

	def __init__(
		self,
		user: str,
		view: str = "open",
		text: str | None = None,
		reach: str = "mine",
		owner: str | None = None,
		filters: str | None = None,
	):
		if view not in LEAD_VIEWS:
			frappe.throw(_("Pick one of {0}, not {1}.").format(", ".join(LEAD_VIEWS), view))
		self.user, self.view, self.text, self.reach, self.owner = user, view, text, reach, owner
		self.filters = filters
		self.stages = stages(LEAD)

	def board(self) -> dict:
		"""A column per status with its newest ``PAGE`` leads and the count of all of them. Every status
		is a column, empty ones too, so a lead can be dragged into any of them. Converted leads keep the
		status they had, so they are one column."""
		rows, totals = self._first_pages(), self._totals()
		if self.view == "converted":
			columns = [{"stage": _("Converted"), "type": "Won", "rows": rows, "count": sum(totals.values())}]
		else:
			columns = [
				{
					"stage": stage.name,
					"type": stage.type,
					"rows": [row for row in rows if row.status == stage.name],
					"count": totals.get(stage.name, 0),
				}
				for stage in self.stages
				if stage.type in self._types()
			]
		return {
			"columns": columns,
			"count": sum(column["count"] for column in columns),
			"days": no_action_days()[0],
		}

	def more(self, stage: str | None, start: int) -> list:
		"""The next leads of one column, after the ``start`` already shown."""
		found, table = self._found(LEAD_FIELDS)
		if self.view != "converted":
			found = found.where(table.status == stage)
		rows = (
			found.orderby(table.modified, order=frappe.qb.desc)
			.orderby(table.name)
			.limit(PAGE)
			.offset(max(cint(start), 0))
			.run(as_dict=True)
		)
		return self._dressed(rows)

	def _first_pages(self) -> list:
		if self.view == "converted":
			return self.more(None, 0)
		found, table = self._found(LEAD_FIELDS)
		# one query for every column: the leads are numbered inside their status, newest first
		place = (
			RowNumber().over(table.status).orderby(table.modified, order=frappe.qb.desc).orderby(table.name)
		)
		numbered = found.select(place.as_("place"))
		rows = (
			frappe.qb.from_(numbered)
			.select(*[Field(name, table=numbered) for name in LEAD_FIELDS])
			.where(Field("place", table=numbered) <= PAGE)
			.orderby(Field("modified", table=numbered), order=frappe.qb.desc)
			.orderby(Field("name", table=numbered))
			.run(as_dict=True)
		)
		return self._dressed(rows)

	def _totals(self) -> dict:
		found, table = self._found(["status"])
		return dict(found.select(Count(table.name)).groupby(table.status).run())

	def _found(self, fields: list[str]):
		extra = {"lead_owner": self.owner} if self.owner else None
		found, table = _found(LEAD, self.user, fields, self.text, self.reach, extra, self.filters)
		if self.view == "converted":
			return found.where((table.converted == 1) | table.status.isin(self._statuses())), table
		return found.where((table.converted == 0) & table.status.isin(self._statuses())), table

	def _types(self) -> tuple:
		return {"open": OPEN_TYPES, "converted": ("Won",), "lost": ("Lost",)}[self.view]

	def _statuses(self) -> list[str]:
		return [stage.name for stage in self.stages if stage.type in self._types()] or [""]

	@staticmethod
	def _dressed(rows: list) -> list:
		_dress(LEAD, rows)
		_add_follow_up(LEAD, rows)
		return rows


def counts(user: str) -> dict:
	"""How many open deals and leads are the user's own, for the menu badges."""
	return {"deals": open_count(DEAL, user), "leads": open_count(LEAD, user)}


def open_count(doctype: str, user: str, mine: bool = True) -> int:
	"""How many open deals or leads are the user's own, or, without ``mine``, all those they reach."""
	if not frappe.has_permission(doctype, "read"):
		return 0
	names = [s.name for s in stages(doctype) if s.type in OPEN_TYPES]
	table = frappe.qb.DocType(doctype)
	found = frappe.qb.from_(table).select(Count(table.name)).where(table.status.isin(names or [""]))
	reached = scope.condition(doctype, user, mine)
	if reached is not None:
		found = found.where(reached)
	for field, value in SPEC[doctype]["filters"].items():
		found = found.where(table[field] == value)
	return found.run()[0][0]


def _records(doctype, user, statuses, fields, text, is_open, reach="mine", extra=None, filters=None) -> list:
	found, table = _found(doctype, user, fields, text, reach, extra, filters)
	rows = (
		found.where(table.status.isin(statuses or [""]))
		.orderby(table.modified, order=frappe.qb.desc)
		.limit(OPEN_LIMIT if is_open else CLOSED_LIMIT)
		.run(as_dict=True)
	)
	return _dress(doctype, rows)


def _found(doctype, user, fields, text, reach="mine", extra=None, filters=None):
	"""The query over one of the user's Pipeline lists, with the search text, the caller's own values
	(``extra``) and the filters the user set (sales_one/pipeline_filters.py)."""
	if reach not in [r["value"] for r in scope.reaches(user)]:
		frappe.throw(_("That list isn't one of yours. Pick another."), frappe.PermissionError)
	found, table = scope.query(doctype, fields, user, mine=reach == "mine")
	found = scope.narrow(found, table, doctype, reach)
	for field, value in (extra or {}).items():
		found = found.where(table[field] == value)
	if text and text.strip():
		pattern = f"%{text.strip()}%"
		found = found.where(
			Criterion.any([table[f].like(pattern) for f in ("name", *SPEC[doctype]["title"])])
		)
	return pipeline_filters.apply(found, table, doctype, filters), table


def _dress(doctype: str, rows: list) -> list:
	"""Each row gets its title and its owner's full name."""
	owners = pipeline_filters.full_names({row.get(scope.OWNER[doctype]) for row in rows})
	for row in rows:
		row.doctype = doctype
		row.title = next((row.get(f) for f in SPEC[doctype]["title"] if row.get(f)), None) or row.name
		row.owner_name = owners.get(row.get(scope.OWNER[doctype]))
	return rows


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
