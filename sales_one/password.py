"""Change password from the Profile page.

The signed-in user proves it's them with their current password, or with this phone's fingerprint or
face (their passkey, see passkey.confirm), and sets a new one. The new password must pass the site's
password policy, as on Frappe's own page. Other sessions are logged out when System Settings asks for it
on a password reset. Passkeys keep working: they don't depend on the password."""

import frappe
from frappe import _
from frappe.auth import MAX_PASSWORD_SIZE
from frappe.core.doctype.user.user import test_password_strength
from frappe.utils import cint, today
from frappe.utils.password import check_password, update_password

from sales_one import passkey


def change(user: str, new_password: str, old_password: str | None = None, credential: dict | None = None):
	# the new password is checked first, so a weak one doesn't use up the finger or face
	_check_new(new_password, old_password)
	if credential:
		passkey.confirm(user, credential, "password")
	elif old_password:
		_check_old(user, old_password)
	else:
		frappe.throw(_("Enter your current password, or use your fingerprint or face."))

	logout_others = cint(frappe.db.get_single_value("System Settings", "logout_on_password_reset"))
	update_password(user, new_password, logout_all_sessions=logout_others)
	# as Frappe does on a password change: restart the expiry count and void an unused reset link
	frappe.db.set_value("User", user, {"last_password_reset_date": today(), "reset_password_key": ""})


def _check_new(new_password: str, old_password: str | None):
	if not new_password:
		frappe.throw(_("Enter a new password."))
	if len(new_password) > MAX_PASSWORD_SIZE:
		frappe.throw(_("The new password is too long. Use at most {0} characters.").format(MAX_PASSWORD_SIZE))
	if old_password and new_password == old_password:
		frappe.throw(_("The new password is the same as your current one. Pick a different one."))
	feedback = (test_password_strength(new_password) or {}).get("feedback") or {}
	if feedback and not feedback.get("password_policy_validation_passed"):
		frappe.throw(_weak_text(feedback), title=_("Password too weak"))


def _check_old(user: str, old_password: str):
	try:
		check_password(user, old_password)
	except frappe.AuthenticationError:
		# not AuthenticationError: the user is signed in, only the password they typed is wrong
		frappe.throw(_("Your current password is wrong. Check it and try again."))


def _weak_text(feedback: dict) -> str:
	"""Frappe's advice as plain text: the app shows messages as text, not HTML."""
	parts = [feedback.get("warning") or _("This password is too easy to guess.")]
	parts += feedback.get("suggestions") or [_("Add a few more letters or another word.")]
	return " ".join(part.rstrip(".") + "." for part in parts if part)
