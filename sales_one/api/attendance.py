"""Check-in API for the Sales One app. The work is in sales_one/attendance.py."""

import frappe

from sales_one import access, attendance

DOCTYPE = "Sales Check In"


@frappe.whitelist(methods=["GET"])
def get_status() -> dict:
	access.require_user()
	frappe.has_permission(DOCTYPE, "read", throw=True)
	return attendance.status(frappe.session.user)


@frappe.whitelist(methods=["POST"])
def check_in(location: dict, client_id: str) -> dict:
	"""Start the day. The status starts as Office; the user changes it from the status menu."""
	access.require_user()
	frappe.has_permission(DOCTYPE, "create", throw=True)
	return attendance.check_in(location, client_id)


@frappe.whitelist(methods=["POST"])
def set_status(status: str) -> dict:
	access.require_user()
	frappe.has_permission("Sales Status Change", "create", throw=True)
	return attendance.set_status(status)


@frappe.whitelist(methods=["POST"])
def check_out(location: dict, client_id: str, note: str | None = None) -> dict:
	access.require_user()
	frappe.has_permission(DOCTYPE, "create", throw=True)
	return attendance.check_out(location, client_id, note)
