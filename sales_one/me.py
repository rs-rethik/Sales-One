"""The Me screen: the sales person's numbers for today, this month's expenses and leave balance (HRMS).
The Profile screen: who the signed-in user is at work."""

import frappe
from frappe.utils import flt, get_first_day, nowdate

from sales_one import access, scope

EXPENSE_LIMIT = 5


def summary(user: str) -> dict:
	employee = employee_of(user)
	return {
		"full_name": frappe.utils.get_fullname(user),
		"designation": frappe.db.get_value("Employee", employee, "designation") if employee else None,
		"today": _today_numbers(user),
		"has_hrms": has_hrms(),
		"employee": employee,
		"expenses": _expenses(employee) if employee else None,
		"leave": _leave(employee) if employee else None,
	}


def profile(user: str) -> dict:
	"""The user's own profile: their user, Sales Person, region and Employee record. Read for the user
	themselves only, so without their read rights on Employee or Sales Person."""
	details = frappe.db.get_value(
		"User", user, ["full_name", "email", "mobile_no", "user_image", "last_login"], as_dict=True
	)
	person = scope.sales_person_of(user)
	return {
		**(details or {}),
		"role": _role_label(user),
		"sales_person": person,
		"reports_to": _reports_to(person),
		"region": scope.region(user),
		"employee": _employee(user),
	}


def _role_label(user: str) -> str:
	roles = set(frappe.get_roles(user))
	if user == "Administrator" or roles & set(access.MANAGER_ROLES):
		return "Manager"
	if scope.REGIONAL in roles:
		return "Regional Manager"
	return "Sales Person"


def _reports_to(person: str | None) -> str | None:
	"""The Sales Person above them in the tree, by name; the tree's root ("Sales Team") isn't a person."""
	if not person:
		return None
	parent = frappe.db.get_value("Sales Person", person, "parent_sales_person")
	if not parent or not frappe.db.get_value("Sales Person", parent, "employee"):
		return None
	return parent


def _employee(user: str) -> dict | None:
	return frappe.db.get_value(
		"Employee",
		{"user_id": user, "status": "Active"},
		["name", "designation", "department", "branch", "company", "date_of_joining"],
		as_dict=True,
	)


def has_hrms() -> bool:
	return "hrms" in frappe.get_installed_apps()


def employee_of(user: str) -> str | None:
	if not has_hrms():
		return None
	return frappe.db.get_value("Employee", {"user_id": user, "status": "Active"}, "name")


def _today_numbers(user: str) -> dict:
	today = nowdate()
	quotes = access.count("Quotation", {"owner": user, "creation": [">=", today], "docstatus": ["<", 2]})
	done = access.count("CRM Task", {"assigned_to": user, "status": "Done", "modified": [">=", today]})
	# visits come with the visit check-in (step 2)
	return {"visits": 0, "quotes": quotes, "tasks_done": done}


def _expenses(employee: str) -> dict | None:
	if not frappe.has_permission("Expense Claim", "read"):
		return None
	rows = frappe.get_list(
		"Expense Claim",
		filters={
			"employee": employee,
			"posting_date": [">=", get_first_day(nowdate())],
			"docstatus": ["<", 2],
		},
		fields=["name", "posting_date", "total_claimed_amount", "status", "approval_status", "docstatus"],
		order_by="posting_date desc",
		limit_page_length=0,
	)
	return {"rows": rows[:EXPENSE_LIMIT], "total": sum(flt(r.total_claimed_amount) for r in rows)}


def _leave(employee: str) -> dict | None:
	from hrms.hr.doctype.leave_application.leave_application import get_leave_details

	try:
		allocation = get_leave_details(employee, nowdate())["leave_allocation"]
	except frappe.PermissionError:
		return None
	types = [{"leave_type": name, **values} for name, values in allocation.items()]
	return {"types": types, "remaining": sum(flt(t["remaining_leaves"]) for t in types)}
