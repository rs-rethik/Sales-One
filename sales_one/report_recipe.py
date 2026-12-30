"""A report a user builds: which records, which columns, filters and sort. This is its recipe, checked and
turned into a query (sales_one/report_run.py runs it).

	{
		"title": "Orders by customer",
		"doctype": "Sales Order",
		"columns": [
			{"value": "customer", "label": "Customer"},
			{"value": "sum(items.stock_qty)", "label": "Kg"},
		],
		"filters": [["transaction_date", "within", "this quarter"]],
		"sort": {"column": 1, "descending": true},
	}

A value is a field, or a formula of fields: + - * / and sum, count, avg, min and max. A dot goes into the
record a link names (``customer.territory``) or into the lines (``items.qty``). A total in any column makes
the report add up by the other columns.

Whoever wrote it, the recipe is not trusted: only fields the user may read get in, records are the ones
the user reaches, and nothing of its text ever becomes SQL."""

import ast
import re

import frappe
from frappe import _
from frappe.model import get_permitted_fields
from frappe.query_builder.functions import Avg, Coalesce, Count, Max, Min, Sum
from frappe.utils import add_days, cint, flt, get_first_day, getdate, nowdate
from frappe.utils.data import get_timespan_date_range
from pypika import CustomFunction
from pypika.functions import NullIf
from pypika.terms import LiteralValue

from sales_one import scope
from sales_one.pipeline_filters import TIMESPANS as PIPELINE_TIMESPANS

MAX_COLUMNS = 20
MAX_FILTERS = 20
MAX_VALUES = 100
MAX_LENGTH = 300  # of one formula
MAX_JOINS = 8
MAX_DEPTH = 4  # customer.customer_group.parent_customer_group.name

NUMBERS = {"Int": "number", "Float": "number", "Currency": "money", "Percent": "percent", "Check": "check"}
KINDS = {
	**NUMBERS,
	"Date": "date",
	"Datetime": "datetime",
	"Link": "pick",
	"Select": "pick",
	**dict.fromkeys(
		("Data", "Small Text", "Text", "Long Text", "Text Editor", "Dynamic Link", "Read Only", "Phone"),
		"text",
	),
	**dict.fromkeys(("Autocomplete", "Barcode", "Time"), "text"),
}
TABLES = ("Table", "Table MultiSelect")
# fields every record has, which are in no form
STANDARD = {
	"name": ("ID", "Data", None),
	"owner": ("Created by", "Link", "User"),
	"modified_by": ("Changed by", "Link", "User"),
	"creation": ("Created", "Datetime", None),
	"modified": ("Last updated", "Datetime", None),
	"docstatus": ("Draft or submitted", "Int", None),
}
# a linked user is only ever a name: nothing else of a login goes into a report
USER_FIELDS = ("name", "full_name")
ME = "me"

FINANCIAL_YEARS = ("this financial year", "last financial year")
TIMESPANS = (
	*PIPELINE_TIMESPANS,
	"last 7 days",
	"last 30 days",
	"last 90 days",
	"next 7 days",
	"next 30 days",
	*FINANCIAL_YEARS,
)
SETS = ("set", "not set")
OPERATORS = {
	"text": ("contains", "is", "is not", *SETS),
	"pick": ("is", "is not", "contains", *SETS),
	"number": (">=", "<=", ">", "<", "is", *SETS),
	"date": ("within", ">=", "<=", *SETS),
	"check": ("is",),
}
OPERATORS["money"] = OPERATORS["percent"] = OPERATORS["number"]
OPERATORS["datetime"] = OPERATORS["date"]
OPERATORS["docstatus"] = ("is", "is not")

DATE_FORMAT = CustomFunction("DATE_FORMAT", ["date", "format"])
CONCAT = CustomFunction("CONCAT", ["year", "dash", "quarter"])
YEAR = CustomFunction("YEAR", ["date"])
QUARTER = CustomFunction("QUARTER", ["date"])
PERIODS = {
	"day": lambda term: DATE_FORMAT(term, "%Y-%m-%d"),
	"month": lambda term: DATE_FORMAT(term, "%Y-%m"),
	"quarter": lambda term: CONCAT(YEAR(term), "-Q", QUARTER(term)),
	"year": lambda term: DATE_FORMAT(term, "%Y"),
}
TOTALS = {"sum": Sum, "count": Count, "avg": Avg, "min": Min, "max": Max}
PATH = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)*")


class Value:
	"""A field or formula of a report as a term of its query."""

	def __init__(self, term, kind: str, label: str = "", options: str | None = None, total: bool = False):
		self.term, self.kind, self.label, self.options, self.total = term, kind, label, options, total
		# a field of the lines, not of the record they are on
		self.lines = False
		# only of records linked to it, which come again on every record that links to them
		self.linked = False
		# a plain field that is a figure to add up (a rate isn't)
		self.adds_up = False


class Source:
	"""The records of a report with what is joined to them: the tables of one query."""

	def __init__(self, doctype: str, user: str, prefix: str = "t"):
		self.doctype, self.user, self.prefix = doctype, user, prefix
		self.table = frappe.qb.DocType(doctype).as_(f"{prefix}0")
		self.joins = {}  # path: (table, doctype, condition)
		self.lines = None  # the one table of lines in use
		self.whole = []  # labels of the record's own amounts that are added up
		self.notes = []

	def query(self):
		"""The records the user reaches, with the joins; the caller selects and filters."""
		found = frappe.qb.from_(self.table)
		for table, _doctype, on in self.joins.values():
			found = found.left_join(table).on(on)
		allowed = readable(self.doctype, self.user)
		return found if allowed is None else found.where(self.table.name.isin(allowed))

	def check(self):
		"""With the lines joined, an amount of the whole record comes once for each line."""
		if self.lines and self.whole:
			frappe.throw(
				_(
					"{0} belongs to the whole {1}, so it would be counted again for every line. "
					"Use a figure of the lines instead, or leave the lines out."
				).format(self.whole[0], _(self.doctype))
			)

	# --- fields ---------------------------------------------------------------------------------

	def field(self, path: str) -> Value:
		*way, name = path.split(".")
		if len(way) >= MAX_DEPTH:
			frappe.throw(_("{0} goes through too many links.").format(path))
		table, doctype, parent, lines = self.table, self.doctype, None, False
		for place, step in enumerate(way):
			df = _docfield(doctype, step, self.user, parent)
			key = ".".join(way[: place + 1])
			if df.fieldtype in TABLES and not place:
				table = self._join_lines(key, df)
				doctype, parent, lines = df.options, self.doctype, True
			elif df.fieldtype == "Link":
				table = self._join_link(key, table[step], df.options)
				doctype, parent = df.options, None
			else:
				frappe.throw(_("{0} in {1} doesn't lead to other fields.").format(step, path))
		df = _docfield(doctype, name, self.user, parent)
		if df.fieldtype not in KINDS:
			frappe.throw(_("{0} can't be shown in a report.").format(path))
		return self._value(table, doctype, df, lines, path)

	def _value(self, table, doctype: str, df, lines: bool, path: str) -> Value:
		kind = "docstatus" if df.fieldname == "docstatus" else KINDS[df.fieldtype]
		term = self._rupees(table, doctype, df, path) if kind == "money" else table[df.fieldname]
		value = Value(term, kind, _(df.label or df.fieldname), df.options if kind == "pick" else None)
		value.lines = lines
		value.linked = path.count(".") > int(lines)
		rate = "rate" in df.fieldname.split("_") or df.fieldname.startswith("conversion")
		value.adds_up = kind in ("number", "money") and not rate and not value.linked
		return value

	def _rupees(self, table, doctype: str, df, path: str):
		"""An amount in the company's currency, whatever currency its record is in."""
		meta = frappe.get_meta(doctype)
		if not df.options or ":" in df.options:
			return table[df.fieldname]
		twin = meta.get_field(f"base_{df.fieldname}")
		if twin and twin.fieldtype == "Currency" and not twin.permlevel:
			return table[twin.fieldname]
		if df.options == "currency":
			# the lines of a deal have no rate of their own: it is on the deal
			owners = [(doctype, table)] + ([(self.doctype, self.table)] if meta.istable else [])
			for owner, owner_table in owners:
				for rate in ("exchange_rate", "conversion_rate"):
					if frappe.get_meta(owner).has_field(rate):
						return table[df.fieldname] * Coalesce(NullIf(owner_table[rate], 0), 1)
		note = _("{0} is shown as entered: other currencies are not converted.").format(_(df.label or path))
		if note not in self.notes:
			self.notes.append(note)
		return table[df.fieldname]

	def _join_lines(self, key: str, df):
		if self.lines and self.lines != key:
			frappe.throw(
				_("A report can show one table of lines at a time, not both {0} and {1}.").format(
					self.lines, key
				)
			)
		self.lines = key
		table = self._next(df.options)
		on = (
			(table.parent == self.table.name)
			& (table.parenttype == self.doctype)
			& (table.parentfield == df.fieldname)
		)
		return self._join(key, table, df.options, on)

	def _join_link(self, key: str, link, doctype: str):
		table = self._next(doctype)
		on = table.name == link
		# a linked record the user can't open stays empty; a user's name is no secret
		if doctype != "User" and key not in self.joins:
			allowed = readable(doctype, self.user)
			if allowed is not None:
				on = on & table.name.isin(allowed)
		return self._join(key, table, doctype, on)

	def _next(self, doctype: str):
		return frappe.qb.DocType(doctype).as_(f"{self.prefix}{len(self.joins) + 1}")

	def _join(self, key: str, table, doctype: str, on):
		if key not in self.joins:
			if len(self.joins) >= MAX_JOINS:
				frappe.throw(_("This report links too many kinds of records together."))
			self.joins[key] = (table, doctype, on)
		return self.joins[key][0]

	# --- formulas -------------------------------------------------------------------------------

	def value(self, text) -> Value:
		"""A field's path or a formula, as a term."""
		if not isinstance(text, str) or not text.strip() or len(text) > MAX_LENGTH:
			frappe.throw(_("A column of this report has no field or formula that can be read."))
		text = text.strip()
		if PATH.fullmatch(text):
			return self.field(text)
		try:
			tree = ast.parse(text, mode="eval").body
		except (SyntaxError, ValueError, RecursionError, MemoryError):
			_unreadable(text)
		value = self._formula(tree, text)
		value.adds_up = value.adds_up and not value.total
		return value

	def _formula(self, node, text: str) -> Value:
		if isinstance(node, ast.Constant) and type(node.value) in (int, float):
			return Value(LiteralValue(repr(node.value)), "number")
		if isinstance(node, ast.Name | ast.Attribute):
			return self.field(_path(node, text))
		if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
			inner = self._number(node.operand, text)
			return self._of(Value(LiteralValue("0") - Coalesce(inner.term, 0), inner.kind), inner)
		if isinstance(node, ast.BinOp):
			return self._sum_of_two(node, text)
		if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and not node.keywords:
			return self._total(node, text)
		_unreadable(text)

	def _number(self, node, text: str) -> Value:
		value = self._formula(node, text)
		if value.kind not in ("number", "money", "percent", "check"):
			frappe.throw(
				_("{0} can't be used in the formula {1}: it isn't a number.").format(value.label, text)
			)
		return value

	def _sum_of_two(self, node, text: str) -> Value:
		one, two = self._number(node.left, text), self._number(node.right, text)
		left, right = Coalesce(one.term, 0), Coalesce(two.term, 0)
		money = "money" in (one.kind, two.kind)
		constant = isinstance(node.left, ast.Constant) or isinstance(node.right, ast.Constant)
		if one.total != two.total and not constant:
			frappe.throw(_("{0} mixes a total with a single record's figure.").format(text))
		if isinstance(node.op, ast.Add):
			term = left + right
		elif isinstance(node.op, ast.Sub):
			term = left - right
		elif isinstance(node.op, ast.Mult):
			term = left * right
		elif isinstance(node.op, ast.Div):
			term = left / NullIf(two.term, 0)
			money = one.kind == "money" and two.kind != "money"
		else:
			_unreadable(text)
		value = self._of(Value(term, "money" if money else "number"), one, two)
		value.adds_up = not isinstance(node.op, ast.Div) and (one.adds_up or two.adds_up)
		return value

	def _total(self, node, text: str) -> Value:
		how = node.func.id.lower()
		if how not in TOTALS or len(node.args) > 1 or (how != "count" and not node.args):
			_unreadable(text)
		if how == "count":
			# records are counted once however many lines they have; count(customer) counts customers
			inner = self._formula(node.args[0], text) if node.args else None
			if inner and inner.total:
				_unreadable(text)
			value = Value(Count(inner.term if inner else self.table.name).distinct(), "number", total=True)
			value.label = _("Number of {0}").format(inner.label) if inner else _("Number")
			return value
		inner = (
			self._formula(node.args[0], text) if how in ("min", "max") else self._number(node.args[0], text)
		)
		if inner.total:
			_unreadable(text)
		if how in ("sum", "avg") and inner.linked:
			frappe.throw(
				_(
					"{0} belongs to a linked record, so it would be counted again for every {1}. "
					"Make the report of those records instead."
				).format(inner.label, _(self.doctype))
			)
		if how in ("sum", "avg") and not inner.lines:
			self.whole.append(inner.label or text)
		value = Value(TOTALS[how](inner.term), inner.kind, inner.label, inner.options, total=True)
		return value

	@staticmethod
	def _of(value: Value, *parts: Value) -> Value:
		value.total = any(part.total for part in parts)
		value.lines = any(part.lines for part in parts)
		fields = [part for part in parts if part.label]
		value.linked = bool(fields) and all(part.linked for part in fields)
		value.label = next((part.label for part in parts if part.label), "")
		return value


class Recipe:
	"""A recipe that was checked for this user. ``clean`` is the recipe to keep and to show."""

	def __init__(self, asked: dict | str, user: str | None = None):
		self.user = user or frappe.session.user
		asked = _parsed(asked)
		self.doctype = _doctype(asked.get("doctype"), self.user)
		self.source = Source(self.doctype, self.user)
		self.columns = self._columns(asked.get("columns"))
		self.grouped = any(column.value.total for column in self.columns)
		self.wheres, self.havings = [], []
		filters = self._filters(asked.get("filters"))
		self.source.check()
		self.clean = {
			"title": str(asked.get("title") or _(self.doctype)).strip()[:140],
			"doctype": self.doctype,
			"columns": [column.asked for column in self.columns],
			"filters": filters,
			"sort": self._sort(asked.get("sort")),
		}

	def _columns(self, asked) -> list:
		if not isinstance(asked, list) or not asked:
			frappe.throw(_("Pick at least one column."))
		if len(asked) > MAX_COLUMNS:
			frappe.throw(_("A report can have at most {0} columns.").format(MAX_COLUMNS))
		return [self._column(row) for row in asked]

	def _column(self, row) -> frappe._dict:
		row = {"value": row} if isinstance(row, str) else row
		if not isinstance(row, dict):
			frappe.throw(_("A column of this report has no field or formula that can be read."))
		value = self.source.value(row.get("value"))
		period = row.get("by") or None
		if period:
			if period not in PERIODS or value.kind not in ("date", "datetime") or value.total:
				frappe.throw(_("{0} can't be shown by {1}.").format(value.label, period))
			value.term, value.kind = PERIODS[period](value.term), "date" if period == "day" else period
		label = str(row.get("label") or value.label or row["value"]).strip()[:80]
		kept = {"value": row["value"].strip(), "label": label}
		if period:
			kept["by"] = period
		return frappe._dict(asked=kept, label=label, value=value)

	def _sort(self, asked) -> dict | None:
		if not isinstance(asked, dict) or asked.get("column") is None:
			return None
		column = cint(asked["column"])
		if not 0 <= column < len(self.columns):
			frappe.throw(_("The report is sorted by a column it doesn't have."))
		return {"column": column, "descending": bool(cint(asked.get("descending")))}

	# --- filters --------------------------------------------------------------------------------

	def _filters(self, asked) -> list:
		asked = asked or []
		if not isinstance(asked, list) or len(asked) > MAX_FILTERS:
			frappe.throw(_("Use at most {0} filters.").format(MAX_FILTERS))
		kept, by_lines = [], {}
		for row in asked:
			if not isinstance(row, list) or len(row) not in (2, 3):
				frappe.throw(_("A filter of this report can't be read. Remove it and try again."))
			text, operator, value = (*row, None)[:3]
			tried = Source(self.doctype, self.user, "f")
			found = tried.value(text)
			value = check_value(found, operator, value)
			kept.append([text.strip(), operator, value])
			if found.total:
				if not self.grouped:
					frappe.throw(_("{0} is a total, but no column of this report is.").format(text))
				self.havings.append(condition(self.source.value(text), operator, value, self.user))
			elif tried.lines and tried.lines != self.source.lines:
				# the report doesn't show these lines: it keeps the records that have such a line
				by_lines.setdefault(tried.lines, []).append((text, operator, value))
			else:
				self.wheres.append(condition(self.source.value(text), operator, value, self.user))
		for place, rows in enumerate(by_lines.values()):
			self.wheres.append(self._having_lines(rows, f"l{place}_"))
		if frappe.get_meta(self.doctype).is_submittable and not any(row[0] == "docstatus" for row in kept):
			self.wheres.append(self.source.table.docstatus < 2)
			self.source.notes.append(_("Cancelled records are left out."))
		return kept

	def _having_lines(self, rows: list, prefix: str):
		"""The records with one line that passes all of these filters."""
		lines = Source(self.doctype, self.user, prefix)
		wheres = [condition(lines.value(text), operator, value, self.user) for text, operator, value in rows]
		found = frappe.qb.from_(lines.table)
		for table, _doctype, on in lines.joins.values():
			found = found.left_join(table).on(on)
		found = found.select(lines.table.name)
		for where in wheres:
			found = found.where(where)
		return self.source.table.name.isin(found)


# --- what the user may read ----------------------------------------------------------------------


def _parsed(asked) -> dict:
	if isinstance(asked, str):
		try:
			asked = frappe.parse_json(asked)
		except ValueError:
			asked = None
	if not isinstance(asked, dict):
		frappe.throw(_("This report can't be read. Ask for it again."))
	return asked


def _doctype(name, user: str) -> str:
	"""The kind of record, when a report can be made of it and the user may read it."""
	if not isinstance(name, str) or not frappe.db.exists("DocType", name):
		frappe.throw(_("There are no records called {0} here.").format(name))
	meta = frappe.get_meta(name)
	if meta.istable:
		frappe.throw(_("{0} are lines of another record: report on that record instead.").format(_(name)))
	if meta.issingle or meta.is_virtual or name == "User":
		frappe.throw(_("A report can't be made of {0}.").format(_(name)))
	_require_read(name, user)
	return name


def _require_read(doctype: str, user: str):
	if not frappe.has_permission(doctype, "read", user=user):
		frappe.throw(
			_("You don't have access to {0}. Ask your manager if you need it.").format(_(doctype)),
			frappe.PermissionError,
		)


def readable(doctype: str, user: str):
	"""The names of the records the user reaches, as a subquery; None when it is all of them."""
	_require_read(doctype, user)
	if doctype in scope.OWNER:
		return None if scope.get(user).everything else scope.query(doctype, ["name"], user)[0]
	sql = frappe.get_list(
		doctype, fields=["name"], user=user, limit_page_length=0, order_by="", run=False
	).strip()
	if " where " not in " ".join(sql.split()).lower():
		return None
	# Frappe's own SQL, with its values already escaped; the query it goes into takes % for a parameter
	return LiteralValue("({})".format(sql.replace("%", "%%")))


def permitted(doctype: str, user: str, parent: str | None = None) -> set[str]:
	"""The fields of a doctype the user may read; a table of lines goes by its parent's rights."""
	if doctype == "User":
		return set(USER_FIELDS)
	if not parent:
		_require_read(doctype, user)
	return set(get_permitted_fields(doctype, parenttype=parent, user=user, permission_type="read"))


def _docfield(doctype: str, name: str, user: str, parent: str | None = None) -> frappe._dict:
	df = frappe.get_meta(doctype).get_field(name)
	if name in STANDARD:
		label, fieldtype, options = STANDARD[name]
		df = frappe._dict(fieldname=name, label=label, fieldtype=fieldtype, options=options)
	# a table is in no column list; what is in it is checked field by field
	readable_field = df and (
		(df.fieldtype in TABLES and _may_read_table(df, doctype, user))
		or (not df.get("is_virtual") and name in permitted(doctype, user, parent))
	)
	if not readable_field:
		# the same words for a field that isn't there and one that is kept from the user
		frappe.throw(_("{0} has no field {1} that you can use.").format(_(doctype), name))
	return df


def _may_read_table(df, doctype: str, user: str) -> bool:
	return not df.permlevel or df.permlevel in frappe.get_meta(doctype).get_permlevel_access(
		"read", user=user
	)


# --- filters -------------------------------------------------------------------------------------


def check_value(found: Value, operator, value):
	"""The filter's value, in the type its field needs."""
	if operator not in OPERATORS.get(found.kind, ()):
		frappe.throw(_("{0} can't be filtered with “{1}”.").format(found.label, operator))
	if operator in SETS:
		return None
	if found.kind in ("text", "pick") and operator in ("is", "is not"):
		values = value if isinstance(value, list) else [value]
		if not 0 < len(values) <= MAX_VALUES or not all(isinstance(v, str) and v.strip() for v in values):
			_no_value(found)
		return values
	if isinstance(value, list | dict) or value is None or not str(value).strip():
		_no_value(found)
	if found.kind == "check":
		return int(str(value).lower() in ("1", "true", "yes"))
	if found.kind == "docstatus":
		return cint(value)
	if found.kind in ("number", "money", "percent"):
		try:
			float(value)
		except ValueError:
			_no_value(found)
		return flt(value)
	value = str(value).strip()
	if operator == "within":
		if value not in TIMESPANS:
			_no_value(found)
	elif found.kind in ("date", "datetime"):
		try:
			value = str(getdate(value))
		except Exception:
			_no_value(found)
	return value


def _no_value(found: Value):
	frappe.throw(_("Pick a value for the {0} filter.").format(found.label))


def condition(found: Value, operator: str, value, user: str):
	column, kind = found.term, found.kind
	if operator in SETS:
		if kind in ("date", "datetime"):
			return column.isnull() if operator == "not set" else column.isnotnull()
		empty = "" if kind in ("text", "pick") else 0
		filled = Coalesce(column, empty)
		return filled == empty if operator == "not set" else filled != empty
	if operator == "contains":
		return column.like(f"%{value}%")
	if kind in ("text", "pick"):
		if found.options == "User":
			value = [user if one == ME else one for one in value]
		return column.isin(value) if operator == "is" else Coalesce(column, "").notin(value)
	if operator == "within":
		first, last = timespan(value)
		return (column >= first) & (column < add_days(last, 1))
	if kind in ("date", "datetime"):
		day = getdate(value)
		# a day is whole on a field that also holds the time
		return column >= day if operator == ">=" else column < add_days(day, 1)
	column = Coalesce(column, 0)
	return {
		"is": column == value,
		"is not": column != value,
		">=": column >= value,
		"<=": column <= value,
		">": column > value,
		"<": column < value,
	}[operator]


def timespan(name: str) -> tuple:
	if name in FINANCIAL_YEARS:
		# April to March
		today = getdate(nowdate())
		year = today.year - (today.month < 4) - (name == "last financial year")
		return getdate(f"{year}-04-01"), add_days(get_first_day(f"{year + 1}-04-01"), -1)
	first, last = get_timespan_date_range(name)
	return getdate(first), getdate(last)


def _path(node, text: str) -> str:
	if isinstance(node, ast.Name):
		return node.id
	if isinstance(node, ast.Attribute):
		return f"{_path(node.value, text)}.{node.attr}"
	_unreadable(text)


def _unreadable(text: str):
	frappe.throw(
		_("The formula {0} can't be used. Use + - * / and sum, count, avg, min or max.").format(text)
	)
