"""The Sales One app at /sales (built from frontend/ into sales.html by `bench build`).

Guests get the page too, so the app can show its own login screen. Signed-in users get the boot data
the app starts with; every API call checks access again.
"""

import frappe
from frappe import _

from sales_one import access, scope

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
		}
	)
	if boot["can_use"]:
		# the lead form says who a new lead goes to: the user, or the Territory Manager of its city
		boot["has_sales_person"] = bool(scope.get(user).sales_person)
	return frappe._dict({"sales_boot": boot, "csrf_token": boot["csrf_token"]})
