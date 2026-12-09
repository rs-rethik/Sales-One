"""Login with fingerprint or face (passkeys) for the Sales One app. The work is in sales_one/passkey.py.

Adding, listing, removing and confirming (app lock, password change) act on the signed-in user's own passkeys only. The two login methods are
open to guests: they hand out a one-use challenge and check the phone's signed answer, and are rate
limited per IP address."""

import frappe
from frappe.rate_limiter import rate_limit

from sales_one import access, passkey

LOGINS_A_MINUTE = 10


@frappe.whitelist(methods=["POST"])
def get_registration_options() -> dict:
	access.require_user()
	return passkey.registration_options(frappe.session.user)


@frappe.whitelist(methods=["POST"])
def add_passkey(credential: dict, device: str | None = None) -> dict:
	access.require_user()
	return passkey.add(frappe.session.user, credential, device or "")


@frappe.whitelist(methods=["GET"])
def get_passkeys() -> list[dict]:
	access.require_user()
	return passkey.passkeys(frappe.session.user)


@frappe.whitelist(methods=["POST"])
def remove_passkey(name: str) -> None:
	access.require_user()
	passkey.remove(frappe.session.user, name)


@frappe.whitelist(methods=["POST"])
def get_confirm_options(purpose: str) -> dict:
	"""For app lock ("unlock") and password change ("password")."""
	access.require_user()
	return passkey.confirm_options(frappe.session.user, purpose)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=LOGINS_A_MINUTE, seconds=60)
def unlock(credential: dict) -> None:
	access.require_user()
	passkey.confirm(frappe.session.user, credential, "unlock")


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=LOGINS_A_MINUTE, seconds=60)
def get_login_options() -> dict:
	return passkey.login_options()


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=LOGINS_A_MINUTE, seconds=60)
def log_in(token: str, credential: dict) -> None:
	passkey.log_in(token, credential)
