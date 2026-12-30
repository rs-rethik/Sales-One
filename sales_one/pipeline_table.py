"""The Pipeline's List and Report views: the same leads and deals as its board (sales_one/pipeline.py),
sorted a page at a time, or added up by stage, owner, territory and so on."""

import frappe
from frappe import _
from frappe.query_builder.functions import Coalesce, Count, Sum
from frappe.utils import cint
from pypika import CustomFunction

from sales_one import pipeline, pipeline_filters, scope
from sales_one.activity import DEAL, LEAD
from sales_one.deal_value import base_value, in_base
from sales_one.paging import page_length

PAGE = 50
DATE_FORMAT = CustomFunction("DATE_FORMAT", ["date", "format"])
FIELDS = {
	DEAL: [*pipeline.DEAL_FIELDS, "source", "creation"],
	LEAD: [*pipeline.LEAD_FIELDS, "source", "lead_temperature"],
}
SORTS = {
	DEAL: (
		"organization",
		"status",
		"deal_value",
		"deal_owner",
		"territory",
		"expected_closure_date",
		"modified",
	),
	LEAD: (
		"lead_name",
		"organization",
		"status",
		"lead_owner",
		"territory",
		"source",
		"creation",
		"modified",
	),
}
# what a report can be grouped by; dates go by month
GROUPS = {
	DEAL: ("status", "deal_owner", "territory", "source", "industry", "expected_closure_date", "creation"),
	LEAD: ("status", "lead_owner", "territory", "source", "lead_temperature", "industry", "creation"),
}
MONTHS = ("expected_closure_date", "creation")


class PipelineTable:
	"""One list of deals or leads: ``view`` is the Pipeline's tab, ``filters`` the user's own."""

	def __init__(self, doctype: str, user: str, view="open", text=None, reach="mine", filters=None):
		views = pipeline.LEAD_VIEWS if doctype == LEAD else ("open", "won", "lost")
		if view not in views:
			frappe.throw(_("Pick one of {0}, not {1}.").format(", ".join(views), view))
		self.doctype, self.user, self.view = doctype, user, view
		self.text, self.reach, self.filters = text, reach, filters

	def page(self, sort: str = "modified", descending: bool = True, start: int = 0, limit: int = 0) -> dict:
		"""The next ``limit`` rows (or ``PAGE``) after ``start``, with the count and value of the whole list."""
		if sort not in SORTS[self.doctype]:
			frappe.throw(_("The list can't be sorted by {0}.").format(sort))
		found, table = self._found(FIELDS[self.doctype])
		order = frappe.qb.desc if descending else frappe.qb.asc
		# an empty value goes last, whichever way the list is sorted
		empty = table[sort].isnull()
		by = in_base(table) if sort == "deal_value" else table[sort]
		rows = (
			found.orderby(empty)
			.orderby(by, order=order)
			.orderby(table.name)
			.limit(page_length(limit, PAGE))
			.offset(max(cint(start), 0))
			.run(as_dict=True)
		)
		pipeline._dress(self.doctype, rows)
		updated = {row.name: row.modified for row in rows}
		pipeline._add_follow_up(self.doctype, rows)
		for row in rows:
			row.modified = updated[row.name]
			if self.doctype == DEAL:
				row.base_value = base_value(row)
		days = pipeline.no_action_days()[1 if self.doctype == DEAL else 0]
		types = {stage.name: stage.type for stage in pipeline.stages(self.doctype)}
		return {"rows": rows, "days": days, "stages": types, **self._totals()}

	def report(self, group_by: str = "status") -> dict:
		"""The list added up by one field: a row for each value with how many and how much."""
		if group_by not in GROUPS[self.doctype]:
			frappe.throw(_("The report can't be grouped by {0}.").format(group_by))
		found, table = self._found([])
		column = table[group_by]
		key = DATE_FORMAT(column, "%Y-%m") if group_by in MONTHS else column
		key = Coalesce(key, "").as_("key")
		rows = found.select(key, *self._sums(table)).groupby(key).run(as_dict=True)
		return {"group_by": group_by, "rows": self._ordered(group_by, rows), **self._totals()}

	def _ordered(self, group_by: str, rows: list) -> list:
		names = (
			pipeline_filters.full_names(row.key for row in rows)
			if group_by == scope.OWNER[self.doctype]
			else {}
		)
		for row in rows:
			row.label = names.get(row.key) or row.key
		if group_by == "status":
			order = {stage.name: place for place, stage in enumerate(pipeline.stages(self.doctype))}
			return sorted(rows, key=lambda row: order.get(row.key, len(order)))
		if group_by in MONTHS:
			return sorted(rows, key=lambda row: (not row.key, row.key))
		return sorted(rows, key=lambda row: (-row.count, row.label.lower()))

	def _totals(self) -> dict:
		found, table = self._found([])
		return found.select(*self._sums(table)).run(as_dict=True)[0]

	def _sums(self, table) -> list:
		sums = [Count(table.name).as_("count")]
		if self.doctype == DEAL:
			sums.append(Coalesce(Sum(in_base(table)), 0).as_("value"))
		return sums

	def _found(self, fields: list[str]):
		if self.doctype == LEAD:
			return pipeline.LeadList(
				self.user, self.view, self.text, self.reach, filters=self.filters
			)._found(fields)
		found, table = pipeline._found(DEAL, self.user, fields, self.text, self.reach, filters=self.filters)
		types = pipeline.OPEN_TYPES if self.view == "open" else (self.view.title(),)
		names = [stage.name for stage in pipeline.stages(DEAL) if stage.type in types]
		return found.where(table.status.isin(names or [""])), table
