"""Expense claims: a salesperson claims several bills at once, and sees their own claims (My claims).

A claim is a draft HRMS Expense Claim for the salesperson's Employee, one row per bill, with the
Employee's expense approver; the approver approves it in HR. Bills are claimed by the amount on the bill
(no per-km fuel or daily allowance yet). Each bill's photo is attached to the claim.

The types offered are the Expense Claim Types with an account for the Employee's company: HRMS refuses
a claim whose type has none.
"""

import frappe
from frappe import _
from frappe.utils import cint, escape_html, flt, getdate, nowdate

from sales_one.capture import attach_own_file
from sales_one.me import has_hrms
from sales_one.paging import page_length

CLAIM = "Expense Claim"
MAX_BILLS = 20
PAGE = 20
DESCRIPTION_LENGTH = 500
BILL_FIELDS = ("expense_date", "expense_type", "amount", "description")
CLAIM_FIELDS = ["name", "posting_date", "total_claimed_amount", "status", "approval_status", "docstatus"]


def form_state() -> dict:
	"""What the claim form needs to know before it saves: the user's Employee and its approver."""
	employee = own_employee(throw=False) if has_hrms() else None
	return {
		"has_employee": bool(employee),
		"expense_approver": _full_name(employee.expense_approver) if employee else None,
		"expense_types": _types_for(employee.company)
		if employee and frappe.has_permission("Expense Claim Type", "read")
		else [],
	}


def claim(values: dict) -> dict:
	"""A draft claim with one row per bill."""
	if not has_hrms():
		frappe.throw(_("Expense claims need the HR app, which isn't installed."))
	if not isinstance(values, dict):
		frappe.throw(_("The form didn't arrive whole. Try again."))
	employee = own_employee()
	bills = _checked_bills(values.get("bills"), employee.company)
	doc = frappe.get_doc(
		{
			"doctype": CLAIM,
			"employee": employee.name,
			"company": employee.company,
			"expense_approver": employee.expense_approver,
			"posting_date": nowdate(),
			"expenses": [{key: bill[key] for key in BILL_FIELDS} for bill in bills],
		}
	).insert()
	for bill in bills:
		if bill["bill_photo"]:
			attach_own_file(bill["bill_photo"], CLAIM, doc.name)
	return {"doctype": CLAIM, "name": doc.name, "has_approver": bool(employee.expense_approver)}


def my_claims(start: int = 0, limit: int = 0) -> dict:
	"""The user's own claims, newest first, a page at a time; cancelled ones left out."""
	employee = own_employee(throw=False) if has_hrms() else None
	if not employee or not frappe.has_permission(CLAIM, "read"):
		return {"rows": [], "more": False, "count": 0}
	limit = page_length(limit, PAGE)
	filters = {"employee": employee.name, "docstatus": ["<", 2]}
	rows = frappe.get_list(
		CLAIM,
		filters=filters,
		fields=CLAIM_FIELDS,
		order_by="posting_date desc, creation desc",
		limit_start=max(cint(start), 0),
		limit_page_length=limit + 1,
	)
	count = frappe.get_list(CLAIM, filters=filters, fields=["count(name) as count"])[0].count
	return {"rows": rows[:limit], "more": len(rows) > limit, "count": count}


def claim_details(name: str) -> dict:
	"""One claim with its bills and the bill photos attached to it."""
	doc = frappe.get_doc(CLAIM, name)
	doc.check_permission("read")
	return {
		**{field: doc.get(field) for field in CLAIM_FIELDS},
		"total_sanctioned_amount": doc.total_sanctioned_amount,
		"expense_approver": _full_name(doc.expense_approver),
		"bills": [
			{
				"expense_date": row.expense_date,
				"expense_type": row.expense_type,
				"amount": row.amount,
				"sanctioned_amount": row.sanctioned_amount,
				"description": row.description,
			}
			for row in doc.expenses
		],
		# the claim's read right was checked just above; its attachments are read for the system
		"photos": frappe.get_all(
			"File",
			filters={"attached_to_doctype": CLAIM, "attached_to_name": doc.name, "is_folder": 0},
			pluck="file_url",
			order_by="creation asc",
		),
	}


def own_employee(throw: bool = True):
	employee = frappe.db.get_value(
		"Employee",
		{"user_id": frappe.session.user, "status": "Active"},
		["name", "company", "expense_approver"],
		as_dict=True,
	)
	if not employee and throw:
		frappe.throw(_("Your user isn't linked to an active Employee in HR. Ask HR to link it first."))
	return employee


def _types_for(company: str) -> list[str]:
	"""The Expense Claim Types with an account for the company, which HRMS needs to take a claim."""
	return frappe.get_list(
		"Expense Claim Type",
		filters=[["Expense Claim Account", "company", "=", company]],
		pluck="name",
		order_by="name asc",
		distinct=True,
	)


def _checked_bills(rows, company: str) -> list[dict]:
	if not isinstance(rows, list) or not rows:
		frappe.throw(_("Add at least one bill."))
	if len(rows) > MAX_BILLS:
		frappe.throw(_("Add up to {0} bills to one claim.").format(MAX_BILLS))
	# read for the system: the check is on the bill's type, not on what the user may read
	types = set(
		frappe.get_all(
			"Expense Claim Account",
			filters={"company": company, "parenttype": "Expense Claim Type"},
			pluck="parent",
		)
	)
	return [_checked_bill(row, index, types) for index, row in enumerate(rows, start=1)]


def _checked_bill(row, index: int, types: set) -> dict:
	if not isinstance(row, dict):
		frappe.throw(_("Bill {0} didn't arrive whole. Try again.").format(index))
	expense_type = str(row.get("expense_type") or "").strip()
	if expense_type not in types:
		frappe.throw(
			_(
				"Bill {0}: pick the type of expense from the list, not {1}. Only types with an account for your company can be claimed."
			).format(index, expense_type or _("nothing"))
		)
	amount = flt(row.get("amount"))
	if amount <= 0:
		frappe.throw(_("Bill {0}: type the amount of the bill (above 0).").format(index))
	expense_date = getdate(row.get("expense_date") or nowdate())
	if expense_date > getdate(nowdate()):
		frappe.throw(
			_("Bill {0}: the bill date can't be in the future ({1}).").format(
				index, frappe.format(expense_date, "Date")
			)
		)
	photo = row.get("bill_photo")
	return {
		"expense_type": expense_type,
		"amount": amount,
		"expense_date": expense_date,
		# HR shows it as rich text: typed text stays text
		"description": escape_html(str(row.get("description") or "").strip()[:DESCRIPTION_LENGTH]) or None,
		"bill_photo": photo if isinstance(photo, str) and photo else None,
	}


def _full_name(user: str | None) -> str | None:
	return frappe.utils.get_fullname(user) if user else None
