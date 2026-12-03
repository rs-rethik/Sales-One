"""Notifications API for the Sales One app. The work is in sales_one/notify.py and sales_one/push.py.

Every method acts on the signed-in user's own notifications, choices and devices, and on nobody else's."""

import frappe
from frappe.rate_limiter import rate_limit

from sales_one import access, notify, push

TESTS_A_MINUTE = 5


@frappe.whitelist(methods=["GET"])
def get_state() -> dict:
	"""What the app needs at start: the user's choices, the unread count and the newest unread ones."""
	access.require_user()
	user = frappe.session.user
	return {
		"settings": notify.settings(user),
		"unread": notify.unread(user),
		"newest": notify.newest_unread(user),
		"can_push": push.available(),
	}


@frappe.whitelist(methods=["GET"])
def get_notifications(start: int = 0) -> dict:
	access.require_user()
	return notify.rows(frappe.session.user, start)


@frappe.whitelist(methods=["POST"])
def mark_read(name: str | None = None, doctype: str | None = None, record: str | None = None) -> int:
	"""Mark one notification read, those of one lead or deal, or all of them. Returns the unread count."""
	access.require_user()
	return notify.mark_read(frappe.session.user, name, (doctype, record) if doctype and record else None)


@frappe.whitelist(methods=["POST"])
def save_settings(
	phone_notifications: bool | None = None,
	lead_assigned: bool | None = None,
	deal_assigned: bool | None = None,
	reassigned: bool | None = None,
	new_message: bool | None = None,
) -> dict:
	access.require_user()
	changes = {
		"phone_notifications": phone_notifications,
		"lead_assigned": lead_assigned,
		"deal_assigned": deal_assigned,
		"reassigned": reassigned,
		"new_message": new_message,
	}
	return notify.save_settings(frappe.session.user, {k: v for k, v in changes.items() if v is not None})


@frappe.whitelist(methods=["GET"])
def get_push_key() -> str:
	"""The site's public key, which the browser needs to subscribe this device."""
	access.require_user()
	if not push.available():
		frappe.throw(frappe._("Phone notifications are not set up on this site. Ask your administrator."))
	return push.public_key()


@frappe.whitelist(methods=["POST"])
def register_device(endpoint: str, p256dh: str, auth: str, platform: str = "") -> str:
	access.require_user()
	user_agent = frappe.get_request_header("User-Agent") or ""
	return push.register(frappe.session.user, endpoint, p256dh, auth, platform, user_agent)


@frappe.whitelist(methods=["POST"])
def unregister_device(endpoint: str, turn_off: bool = False) -> None:
	"""Take this phone off: on log out, or (``turn_off``) when the user turns Phone notifications off.
	Works without Sales One access too, so a user who lost the role can still take their phone off."""
	user = frappe.session.user
	if user == "Guest":
		return
	push.unregister(user, endpoint)
	if turn_off and not push.has_device(user):
		notify.save_settings(user, {"phone_notifications": False})


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=TESTS_A_MINUTE, seconds=60)
def send_test() -> dict:
	access.require_user()
	return notify.send_test(frappe.session.user)
