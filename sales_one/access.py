"""Who may use Sales One."""

import frappe
from frappe import _

USER_ROLES = ("Sales One User", "Sales One Regional Manager", "Sales One Manager", "System Manager")
MANAGER_ROLES = ("Sales One Manager", "System Manager")


def can_use(user: str | None = None) -> bool:
	user = user or frappe.session.user
	if user == "Guest":
		return False
	return user == "Administrator" or bool(set(USER_ROLES) & set(frappe.get_roles(user)))


def is_manager(user: str | None = None) -> bool:
	user = user or frappe.session.user
	return user == "Administrator" or bool(set(MANAGER_ROLES) & set(frappe.get_roles(user)))


def require_user():
	if not can_use():
		frappe.throw(
			_("You don't have access to Sales One. Ask your manager for the Sales One User role."),
			frappe.PermissionError,
		)


def has_app_permission() -> bool:
	"""Shows Sales One on Frappe's apps screen only to its users."""
	return can_use()


def count(doctype: str, filters: dict) -> int:
	"""How many records the user may read match the filters: one COUNT query, with permissions."""
	if not frappe.has_permission(doctype, "read"):
		return 0
	rows = frappe.get_list(doctype, filters=filters, fields=["count(name) as total"], limit_page_length=1)
	return rows[0].total if rows else 0
