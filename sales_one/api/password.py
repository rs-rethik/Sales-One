"""Change password for the Sales One app. The work is in sales_one/password.py."""

import frappe
from frappe.rate_limiter import rate_limit

from sales_one import access, password

TRIES_A_MINUTE = 5  # a wrong current password can't be guessed at speed


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=TRIES_A_MINUTE, seconds=60)
def change_password(
	new_password: str, old_password: str | None = None, credential: dict | None = None
) -> None:
	"""Prove it's you with old_password, or with credential: this phone's passkey answer to
	sales_one.api.passkey.get_confirm_options("password")."""
	access.require_user()
	password.change(frappe.session.user, new_password, old_password, credential)
