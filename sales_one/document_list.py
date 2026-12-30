"""The Quotations and Sales orders lists: a page at a time, searched, filtered and sorted, with the count
and value of the whole list. ERPNext's own permissions decide what is in it."""

import frappe
from frappe import _
from frappe.utils import cint, flt

from sales_one import order_flow, selling
from sales_one.customers import OPEN_ORDER
from sales_one.paging import page_length
from sales_one.pipeline_filters import full_names

PAGE = 50
# the orders that wait for the user's step in their workflow, whoever made them
APPROVAL = "approval"
DOCTYPES = {"quotes": "Quotation", "orders": "Sales Order"}
SHARED = [
	"name",
	"customer_name",
	"status",
	"docstatus",
	"grand_total",
	"base_grand_total",
	"currency",
	"transaction_date",
	"owner",
]
FIELDS = {
	"quotes": [*SHARED, "party_name", "valid_till"],
	"orders": [*SHARED, "customer", "delivery_date", "per_delivered"],
}
VIEWS = {
	"quotes": {
		"all": {"docstatus": ["<", 2]},
		"draft": {"docstatus": 0},
		"sent": {"docstatus": 1, "status": ["in", ("Open", "Replied")]},
		"ordered": {"docstatus": 1, "status": ["in", ("Partially Ordered", "Ordered")]},
		"lost": {"docstatus": 1, "status": ["in", ("Lost", "Expired")]},
	},
	"orders": {
		"open": {"docstatus": 1, "status": ["in", OPEN_ORDER]},
		"draft": {"docstatus": 0},
		"done": {"docstatus": 1, "status": ["in", ("Completed", "Closed")]},
		"all": {"docstatus": ["<", 2]},
	},
}
SORTS = {
	"quotes": ("customer_name", "status", "grand_total", "owner", "valid_till", "transaction_date"),
	"orders": (
		"customer_name",
		"status",
		"grand_total",
		"owner",
		"per_delivered",
		"delivery_date",
		"transaction_date",
	),
}


def page(
	user: str,
	kind: str,
	view: str,
	mine: bool,
	text: str | None = None,
	sort: str = "transaction_date",
	descending: bool = True,
	start: int = 0,
	limit: int = 0,
) -> dict:
	"""``limit`` rows after ``start``, or ``PAGE``. ``mine``: only the ones the user made (the approvals are never their
	own only)."""
	approval = kind == "orders" and view == APPROVAL
	if view not in VIEWS[kind] and not approval:
		frappe.throw(_("Pick one of {0}, not {1}.").format(", ".join(VIEWS[kind]), view))
	if sort not in SORTS[kind]:
		frappe.throw(_("The list can't be sorted by {0}.").format(sort))
	if approval:
		asked = {"filters": {"name": ["in", order_flow.for_me() or [""]]}}
	else:
		asked = {"filters": {**VIEWS[kind][view], **({"owner": user} if mine else {})}}
	if text and text.strip():
		pattern = f"%{text.strip()}%"
		asked["or_filters"] = {"name": ["like", pattern], "customer_name": ["like", pattern]}
	way = "desc" if cint(descending) else "asc"
	# amounts in several currencies compare in the company's
	column = "base_grand_total" if sort == "grand_total" else sort
	workflow = selling._workflow("Sales Order") if kind == "orders" else None
	state = workflow.workflow_state_field if workflow else None
	rows = frappe.get_list(
		DOCTYPES[kind],
		fields=[*FIELDS[kind], *([state] if state else [])],
		order_by=f"{column} {way}, creation desc, name asc",
		limit_start=max(cint(start), 0),
		limit_page_length=page_length(limit, PAGE),
		**asked,
	)
	names = full_names(row.owner for row in rows)
	for row in rows:
		row.owner_name = names.get(row.owner) or row.owner
		if state:
			row.flow_state = order_flow.badge_state(row.docstatus, row.get(state))
	total = frappe.get_list(
		DOCTYPES[kind], fields=["count(name) as count", "sum(base_grand_total) as value"], **asked
	)[0]
	return {"rows": rows, "count": cint(total.count), "value": flt(total.value)}
