"""The Leads page: the leads a salesperson reaches, newest first, with a search."""

import frappe
from frappe.query_builder import Order

from sales_one import scope
from sales_one.activity import LEAD

PAGE = 20
VIEWS = ("mine", "all")
FIELDS = ["name", "lead_name", "organization", "mobile_no", "status", "lead_owner", "converted", "creation"]


def lead_list(view: str = "mine", text: str | None = None, start: int = 0) -> dict:
	"""``mine``: the user's own leads (owner or assigned); ``all``: every lead their scope reaches (their
	region or team). ``text`` matches the lead's name, company, mobile number or ID."""
	query, table = scope.query(LEAD, FIELDS, mine=view == "mine")
	pattern = _pattern(text)
	if pattern:
		query = query.where(
			table.lead_name.like(pattern)
			| table.organization.like(pattern)
			| table.mobile_no.like(pattern)
			| table.name.like(pattern)
		)
	rows = query.orderby(table.creation, order=Order.desc).limit(PAGE + 1).offset(start).run(as_dict=True)
	more = len(rows) > PAGE
	rows = rows[:PAGE]
	owners = {row.lead_owner for row in rows if row.lead_owner}
	names = (
		dict(
			frappe.get_all(
				"User", filters={"name": ["in", list(owners)]}, fields=["name", "full_name"], as_list=True
			)
		)
		if owners
		else {}
	)
	for row in rows:
		row.owner_name = names.get(row.lead_owner)
	return {
		"rows": rows,
		"more": more,
		"stages": frappe.get_all(f"{LEAD} Status", fields=["name", "type"], order_by="position asc"),
	}


def _pattern(text: str | None) -> str | None:
	text = (text or "").strip()[:100].replace("%", "").replace("_", r"\_")
	return f"%{text}%" if text else None
