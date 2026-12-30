"""Runs a report's recipe (sales_one/report_recipe.py) as the user: a page of it for the screen with the
count and totals of all of it, or the whole of it as an Excel file."""

import frappe
from frappe import _
from frappe.query_builder.functions import Count, Sum
from frappe.query_builder.terms import NamedParameterWrapper
from frappe.utils import cint, flt, formatdate, getdate, strip_html
from frappe.utils.xlsxutils import make_xlsx

from sales_one.paging import page_length
from sales_one.pipeline_filters import full_names
from sales_one.report_recipe import Recipe

PAGE = 50
MAX_EXPORT = 10000
SECONDS = 20  # one report may keep the database busy this long
DOCSTATUS = {0: "Draft", 1: "Submitted", 2: "Cancelled"}
NUMBERS = ("number", "money", "percent")


class Report:
	def __init__(self, asked: dict | str, user: str | None = None):
		self.recipe = Recipe(asked, user)
		self.source = self.recipe.source
		self.columns = self.recipe.columns

	def page(self, start: int = 0, limit: int = 0) -> dict:
		"""The next ``limit`` rows (or ``PAGE``) after ``start``."""
		start = max(cint(start), 0)
		with time_limit():
			count, totals = self._totals()
			rows = self._rows(page_length(limit, PAGE), start)
		return {
			"recipe": self.recipe.clean,
			"columns": [
				{"field": f"c{place}", "label": column.label, "kind": self._kind(column)}
				for place, column in enumerate(self.columns)
			],
			"grouped": self.recipe.grouped,
			"rows": [{"name": f"r{start + place}", **row} for place, row in enumerate(rows)],
			"count": count,
			"totals": totals,
			"notes": self.source.notes,
		}

	def excel(self) -> bytes:
		"""Every row, with the columns, order and totals of the screen."""
		with time_limit():
			count, totals = self._totals()
			if count > MAX_EXPORT:
				frappe.throw(
					_("This report has {0} rows. Excel export takes up to {1}: add a filter first.").format(
						f"{count:,}", f"{MAX_EXPORT:,}"
					)
				)
			rows = self._rows(MAX_EXPORT)
		keys = [f"c{place}" for place in range(len(self.columns))]
		kinds = [self._kind(column) for column in self.columns]
		sheet = [[column.label for column in self.columns]]
		sheet += [[_cell(row[key], kind) for key, kind in zip(keys, kinds, strict=True)] for row in rows]
		if rows and any(total is not None for total in totals.values()):
			last = [totals.get(key) for key in keys]
			if last[0] is None:
				last[0] = _("Total")
			sheet.append(last)
		widths = [30 if kind in ("text", "pick") else 16 for kind in kinds]
		return make_xlsx(sheet, self.recipe.clean["title"][:31], column_widths=widths).getvalue()

	def choices(self, limit: int) -> list[dict]:
		"""The values of the first column, the most used first, each {value, label}."""
		with time_limit():
			rows = self._rows(limit, dress=False)
		values = [row.c0 for row in rows if row.c0]
		names = full_names(values) if self.columns[0].value.options == "User" else {}
		return [{"value": value, "label": names.get(value) or value} for value in values]

	@staticmethod
	def _kind(column) -> str:
		return column.value.kind

	# --- queries --------------------------------------------------------------------------------

	def _found(self):
		found = self.source.query()
		for where in self.recipe.wheres:
			found = found.where(where)
		return found

	def _grouped(self):
		"""The rows of a report with totals, before they are sorted."""
		found = self._found()
		for column in self.columns:
			if not column.value.total:
				found = found.groupby(column.value.term)
		for having in self.recipe.havings:
			found = found.having(having)
		return found

	def _rows(self, limit: int, start: int = 0, dress: bool = True) -> list[dict]:
		found = self._grouped() if self.recipe.grouped else self._found()
		found = found.select(*[c.value.term.as_(f"c{place}") for place, c in enumerate(self.columns)])
		if not self.recipe.grouped:
			found = found.select(self.source.table.name.as_("record"))
		rows = run(self._sorted(found).limit(limit).offset(start))
		return self._dress(rows) if dress else rows

	def _sorted(self, found):
		asc, desc = frappe.qb.asc, frappe.qb.desc
		sort = self.recipe.clean["sort"]
		if sort:
			term = self.columns[sort["column"]].value.term
			# an empty value goes last, whichever way the report is sorted
			found = found.orderby(term.isnull()).orderby(term, order=desc if sort["descending"] else asc)
		elif not self.recipe.grouped:
			found = found.orderby(self.source.table.creation, order=desc)
		# then an order that never changes, so no row is on two pages or on none
		if self.recipe.grouped:
			for column in self.columns:
				if not column.value.total:
					found = found.orderby(column.value.term)
			return found
		found = found.orderby(self.source.table.name)
		if self.source.lines:
			lines = self.source.joins[self.source.lines][0]
			found = found.orderby(lines.idx).orderby(lines.name)
		return found

	def _totals(self) -> tuple[int, dict]:
		"""How many rows, and each column's figure over all of them (None: it doesn't add up)."""
		return self._grouped_totals() if self.recipe.grouped else self._list_totals()

	def _list_totals(self):
		sums = {
			f"c{place}": Sum(column.value.term).as_(f"c{place}")
			for place, column in enumerate(self.columns)
			# with its lines shown, the record's own amount comes once for each line
			if column.value.adds_up and (column.value.lines or not self.source.lines)
		}
		row = run(self._found().select(Count("*").as_("count"), *sums.values()))[0]
		return row.count, self._each(row)

	def _grouped_totals(self):
		totals = {f"c{p}": c.value for p, c in enumerate(self.columns) if c.value.total}
		each = self._grouped().select(*[value.term.as_(key) for key, value in totals.items()])
		if not self.recipe.havings:
			count = run(frappe.qb.from_(each.as_("each_row")).select(Count("*").as_("count")))[0].count
			# without the groups: a customer in two of them is counted once, and an average is a true one
			whole = self._found().select(*[value.term.as_(key) for key, value in totals.items()])
			return count, self._each(run(whole)[0])
		# only some of the groups are shown: what they add up to, for the columns that are sums
		each = each.as_("each_row")
		sums = [Sum(each[key]).as_(key) for key in totals if self._is_sum(key)]
		row = run(frappe.qb.from_(each).select(Count("*").as_("count"), *sums))[0]
		return row.count, self._each(row)

	def _is_sum(self, key: str) -> bool:
		text = self.columns[int(key[1:])].asked["value"].replace(" ", "").lower()
		return text.startswith("sum(") and text.count("(") == 1 and text.endswith(")")

	def _each(self, row) -> dict:
		return {
			f"c{place}": row.get(f"c{place}") if self._kind(column) in NUMBERS else None
			for place, column in enumerate(self.columns)
		}

	def _dress(self, rows: list) -> list[dict]:
		"""A person by name, and text without its formatting."""
		for place, column in enumerate(self.columns):
			key = f"c{place}"
			if column.value.options == "User":
				names = full_names({row[key] for row in rows})
				for row in rows:
					row[key] = names.get(row[key]) or row[key]
			elif self._kind(column) == "docstatus":
				for row in rows:
					row[key] = _(DOCSTATUS.get(row[key], ""))
			elif self._kind(column) == "text":
				for row in rows:
					if isinstance(row[key], str) and "<" in row[key]:
						row[key] = strip_html(row[key]).strip()
		return rows


def run(query) -> list:
	params = NamedParameterWrapper()
	sql = query.get_sql(param_wrapper=params)
	# always with parameters: a % in Frappe's own conditions is written as %% (report_recipe.readable)
	return frappe.db.sql(sql, params.get_parameters() or {"none": None}, as_dict=True)


class time_limit:
	"""Stops a report that would keep the database busy, with words a user can act on."""

	def __enter__(self):
		self.limit = frappe.db.execution_timeout(SECONDS)
		self.limit.__enter__()

	def __exit__(self, kind, error, trace):
		self.limit.__exit__(None, None, None)
		if kind and issubclass(kind, frappe.QueryTimeoutError):
			frappe.throw(_("This report takes too long. Add a filter, such as a shorter period."))


def _cell(value, kind: str):
	if value is None:
		return ""
	if kind == "month":
		return formatdate(getdate(f"{value}-01"), "MMM yyyy")
	if kind == "quarter":
		year, quarter = value.split("-")
		return f"{quarter} {year}"
	if kind == "date":
		return getdate(value)
	if kind == "check":
		return _("Yes") if value else _("No")
	if kind in NUMBERS:
		return flt(value, 2) if isinstance(value, float) else value
	return value
