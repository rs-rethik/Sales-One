"""The Profile screen: who the signed-in user is at work."""

import frappe

from sales_one import access, scope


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
