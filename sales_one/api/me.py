"""Profile API for the Sales One app. The work is in sales_one/me.py."""

import frappe

from sales_one import access, me


@frappe.whitelist(methods=["GET"])
def get_profile() -> dict:
	access.require_user()
	return me.profile(frappe.session.user)
