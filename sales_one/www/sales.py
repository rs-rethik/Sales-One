"""The Sales One app at /sales (built from frontend/ into sales.html by `bench build`).

Guests get the page too, so the app can show its own login screen. Signed-in users get the boot data
the app starts with; every API call checks access again.
"""

import frappe
from frappe import _

from sales_one import access, customer_setup, scope, stock_jarvis

no_cache = 1


def get_context(context):
	context.boot = get_boot()
	return context


@frappe.whitelist(methods=["POST"])
def get_context_for_dev() -> dict:
	if not frappe.conf.developer_mode:
		frappe.throw(_("This method is only meant for developer mode"))
	return get_boot()


def get_boot() -> dict:
	user = frappe.session.user
	boot = {"user": user, "site_name": frappe.local.site, "csrf_token": frappe.sessions.get_csrf_token()}
	if user == "Guest":
		return frappe._dict({"sales_boot": boot, "csrf_token": boot["csrf_token"]})

	boot.update(
		{
			"full_name": frappe.utils.get_fullname(user),
			"user_image": frappe.db.get_value("User", user, "user_image"),
			"can_use": access.can_use(user),
			"is_manager": access.is_manager(user),
		}
	)
	if boot["can_use"]:
		# Ask AI on Stock is answered by Jarvis
		boot["has_jarvis"] = stock_jarvis.is_ready(user)
		# Jarvis's answer comes through Frappe's socket server
		boot["socketio_port"] = frappe.conf.socketio_port
		boot["customer_wizard"] = customer_setup.wizard_available()
		# which lists of leads and deals this user gets (Mine, My region or My team, Unassigned...)
		boot["reaches"] = scope.reaches(user)
		boot["has_sales_person"] = bool(scope.get(user).sales_person)
		boot["can_create"] = _can_create(("CRM Lead", "CRM Deal"))
	return frappe._dict({"sales_boot": boot, "csrf_token": boot["csrf_token"]})


def _can_create(doctypes: tuple[str, ...]) -> dict:
	"""Which create actions the user may use; the screens hide the others. Saving checks again."""
	allowed = {}
	for doctype in doctypes:
		if frappe.has_permission(doctype, "create"):
			allowed[doctype] = True
		else:
			allowed[doctype] = False
	return allowed
