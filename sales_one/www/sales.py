"""The Sales One app at /sales (built from frontend/ into sales.html by `bench build`).

Guests get the page too, so the app can show its own login screen. Signed-in users get the boot data
the app starts with; every API call checks access again.
"""

import frappe
from frappe import _

from sales_one import (
	access,
	ai,
	chat,
	create,
	customer_setup,
	mail,
	me,
	report_jarvis,
	scope,
	stock_jarvis,
	team,
)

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
		boot["has_inbox"] = chat.has_inbox()
		# email in Chat: the mailboxes a manager shared with this user (sales_one/mail.py)
		boot["has_mail"] = mail.has_mail(user)
		# AI reply suggestions and the Fix button in Chat: Sales One's own AI key (sales_one/ai.py)
		boot["has_ai"] = ai.is_set_up()
		# Ask AI on Stock is answered by Jarvis
		boot["has_jarvis"] = stock_jarvis.is_ready(user)
		# Reports can be asked for in words, also of Jarvis
		boot["has_report_ai"] = report_jarvis.is_ready(user)
		# the Chat screen's live updates come through Frappe's socket server
		boot["socketio_port"] = frappe.conf.socketio_port
		boot["has_hrms"] = "hrms" in frappe.get_installed_apps()
		# Frappe HR's own app (/hrms) works only for a user with an active Employee record
		boot["has_hr_app"] = bool(me.employee_of(user))
		boot["company"] = create.default_company()
		boot["customer_wizard"] = customer_setup.wizard_available()
		# which Pipeline lists this user gets (Mine, My region or My team, Unassigned...)
		boot["reaches"] = scope.reaches(user)
		boot["has_sales_person"] = bool(scope.get(user).sales_person)
		# whose numbers Team shows: all (a manager), team (a regional manager) or me
		boot["team_reach"] = team.reach(user)
		boot["can_create"] = _can_create(
			("CRM Lead", "CRM Deal", "Quotation", "Sales Order", "Payment Entry", "CRM Task", "Expense Claim")
		)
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
