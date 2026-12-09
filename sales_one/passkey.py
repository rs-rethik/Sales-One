"""Login with fingerprint or face (passkeys, WebAuthn) for Sales One.

A user who logged in with their password adds a passkey once on their phone. After that the phone's
fingerprint or face logs them in. The phone keeps the private key; Sales One keeps only the public key
(Sales One Passkey), which can't be used to log in.

A passkey is enough on its own, also when two-factor login is on: the phone and the finger (or face) are
two factors already. Frappe's own checks after login still apply: allowed IP addresses and login hours.

py_webauthn does the checks: the challenge, the site's origin and domain, the signature, that the user
verified (finger or face, not only a tap) and that the phone's counter didn't go back.

App lock and password change use the same passkey: the signed-in user confirms it's them with their finger
or face (confirm). The lock itself lives on the phone; this checks the answer."""

import hashlib
import hmac
import json
import secrets
from urllib.parse import urlparse

import frappe
from frappe import _
from frappe.utils import get_fullname, get_url, now_datetime
from frappe.utils.password import get_encryption_key
from webauthn import (
	generate_authentication_options,
	generate_registration_options,
	options_to_json,
	verify_authentication_response,
	verify_registration_response,
)
from webauthn.helpers import base64url_to_bytes, bytes_to_base64url
from webauthn.helpers.exceptions import WebAuthnException
from webauthn.helpers.structs import (
	AuthenticatorAttachment,
	AuthenticatorSelectionCriteria,
	PublicKeyCredentialDescriptor,
	ResidentKeyRequirement,
	UserVerificationRequirement,
)

from sales_one import access

PASSKEY = "Sales One Passkey"
RP_NAME = "Sales One"
TIMEOUT_MS = 60000  # how long the phone waits for the finger or face
CHALLENGE_TTL = 120  # seconds a challenge stays valid; longer than the phone's own wait
DEVICE_LENGTH = 140
PURPOSES = ("unlock", "password")  # what a signed-in user confirms with their passkey


def registration_options(user: str) -> dict:
	"""What the phone needs to make a passkey for this user. Its challenge is kept for one use."""
	rp_id, _origin = relying_party()
	options = generate_registration_options(
		rp_id=rp_id,
		rp_name=RP_NAME,
		user_id=user_handle(user),
		user_name=user,
		user_display_name=get_fullname(user),
		timeout=TIMEOUT_MS,
		authenticator_selection=AuthenticatorSelectionCriteria(
			# the phone's own lock (fingerprint or face), kept on the phone so login needs no username
			authenticator_attachment=AuthenticatorAttachment.PLATFORM,
			resident_key=ResidentKeyRequirement.REQUIRED,
			user_verification=UserVerificationRequirement.REQUIRED,
		),
		# a phone that has one already isn't offered a second
		exclude_credentials=[
			PublicKeyCredentialDescriptor(id=base64url_to_bytes(credential))
			for credential in frappe.get_all(PASSKEY, filters={"user": user}, pluck="credential_id")
		],
	)
	_keep_challenge(_challenge_key("add", user), options.challenge)
	return json.loads(options_to_json(options))


def add(user: str, credential: dict, device: str) -> dict:
	"""Check the phone's new passkey and keep its public key."""
	challenge = _take_challenge(_challenge_key("add", user))
	if not challenge:
		frappe.throw(_("Adding the fingerprint or face took too long. Try again."))
	rp_id, origin = relying_party()
	try:
		verified = verify_registration_response(
			credential=credential,
			expected_challenge=challenge,
			expected_rp_id=rp_id,
			expected_origin=origin,
			require_user_verification=True,
		)
	except (WebAuthnException, ValueError) as e:
		frappe.log_error("Sales One passkey not added", str(e))
		frappe.throw(_("This phone's fingerprint or face couldn't be added. Try again."))
	# a credential record made only here, for the signed-in user: no user has rights on the doctype
	doc = frappe.get_doc(
		{
			"doctype": PASSKEY,
			"user": user,
			"device": (device or "").strip()[:DEVICE_LENGTH] or _("This device"),
			"credential_id": bytes_to_base64url(verified.credential_id),
			"public_key": bytes_to_base64url(verified.credential_public_key),
			"sign_count": verified.sign_count,
		}
	).insert(ignore_permissions=True)
	return _row(doc)


def login_options() -> dict:
	"""What the phone needs to log in with any passkey it has for this site. The token names the
	challenge: guests share one session, so the challenge can't be kept on it."""
	rp_id, _origin = relying_party()
	options = generate_authentication_options(
		rp_id=rp_id, timeout=TIMEOUT_MS, user_verification=UserVerificationRequirement.REQUIRED
	)
	token = secrets.token_urlsafe(24)
	_keep_challenge(_challenge_key("login", token), options.challenge)
	return {"token": token, "options": json.loads(options_to_json(options))}


def log_in(token: str, credential: dict):
	"""Check the phone's answer and log its user in. Every failure gets the same message, so a
	guess learns nothing about which passkeys exist."""
	challenge = _take_challenge(_challenge_key("login", token))
	if not challenge:
		_refuse(_("Logging in took too long. Try again."))
	passkey = _verified(challenge, credential)
	if not frappe.db.get_value("User", passkey.user, "enabled") or not access.can_use(passkey.user):
		_refuse(_("This account can't use Sales One. Ask your manager."))
	_note_use(passkey)
	frappe.local.login_manager.login_as(passkey.user)


def confirm_options(user: str, purpose: str) -> dict:
	"""The signed-in user confirms it's them (app lock, password change): the phone is asked for this
	user's own passkeys only, so it goes straight to the finger or face instead of a list of accounts.
	Each purpose keeps its own challenge, so an answer for one can't be used for the other."""
	if purpose not in PURPOSES:
		frappe.throw(_("Pick one of {0}, not {1}.").format(", ".join(PURPOSES), purpose))
	rp_id, _origin = relying_party()
	options = generate_authentication_options(
		rp_id=rp_id,
		timeout=TIMEOUT_MS,
		user_verification=UserVerificationRequirement.REQUIRED,
		allow_credentials=[
			PublicKeyCredentialDescriptor(id=base64url_to_bytes(credential))
			for credential in frappe.get_all(PASSKEY, filters={"user": user}, pluck="credential_id")
		],
	)
	_keep_challenge(_challenge_key(purpose, user), options.challenge)
	return json.loads(options_to_json(options))


def confirm(user: str, credential: dict, purpose: str):
	"""Check that the signed-in user answered with their own passkey. No new session."""
	challenge = _take_challenge(_challenge_key(purpose, user)) if purpose in PURPOSES else None
	if not challenge:
		_refuse(_("That took too long. Try again."))
	passkey = _verified(challenge, credential)
	if passkey.user != user:
		_refuse()
	_note_use(passkey)


def passkeys(user: str) -> list[dict]:
	"""The user's own passkeys: the doctype has no user rights, so this reads it for them."""
	rows = frappe.get_all(
		PASSKEY,
		filters={"user": user},
		fields=["name", "device", "creation", "last_used", "credential_id"],
		order_by="creation desc",
	)
	return [_row(row) for row in rows]


def remove(user: str, name: str):
	"""Remove one of the user's own passkeys. The phone may still offer it; it no longer logs in."""
	owner = frappe.db.get_value(PASSKEY, name, "user") if name else None
	if not owner or owner != user:
		frappe.throw(_("That fingerprint or face login isn't yours or was removed already."))
	frappe.delete_doc(PASSKEY, name, ignore_permissions=True)  # checked above: the user's own


def on_user_trash(doc, method=None):
	"""A deleted user's passkeys go with them (their link would stop the delete)."""
	if doc.name:
		frappe.db.delete(PASSKEY, {"user": doc.name})


def relying_party() -> tuple[str, str]:
	"""The site's domain and origin, which every passkey is bound to: https://erptest.pranera.in."""
	origin = get_url().rstrip("/")
	return urlparse(origin).hostname, origin


def user_handle(user: str) -> bytes:
	"""The user's id inside the passkey: a keyed hash, not the email, as WebAuthn asks."""
	return hmac.new(get_encryption_key().encode(), user.encode(), hashlib.sha256).digest()


def _verified(challenge: bytes, credential: dict):
	"""The passkey that signed this answer to the challenge, once every WebAuthn check passed."""
	passkey = _passkey_of(credential)
	if not passkey:
		_refuse()
	rp_id, origin = relying_party()
	try:
		verified = verify_authentication_response(
			credential=credential,
			expected_challenge=challenge,
			expected_rp_id=rp_id,
			expected_origin=origin,
			credential_public_key=base64url_to_bytes(passkey.public_key),
			credential_current_sign_count=passkey.sign_count,
			require_user_verification=True,
		)
	except (WebAuthnException, ValueError):
		# not logged: anyone can send these, and they would fill the Error Log
		_refuse()
	if not _same_user(credential, passkey.user):
		_refuse()
	passkey.sign_count = verified.new_sign_count
	return passkey


def _note_use(passkey):
	passkey.last_used = now_datetime()
	passkey.save(ignore_permissions=True)  # the app's own record of the login, not the user's data


def _passkey_of(credential: dict):
	credential_id = credential.get("rawId") if isinstance(credential, dict) else None
	if not isinstance(credential_id, str) or not credential_id:
		return None
	name = frappe.db.get_value(PASSKEY, {"credential_id": credential_id}, "name")
	return frappe.get_doc(PASSKEY, name) if name else None


def _same_user(credential: dict, user: str) -> bool:
	"""The phone also says whose passkey it is: it must be the user the passkey was made for."""
	handle = (credential.get("response") or {}).get("userHandle")
	if not handle:
		return True
	try:
		return hmac.compare_digest(base64url_to_bytes(handle), user_handle(user))
	except (TypeError, ValueError):
		return False


def _refuse(message: str | None = None):
	frappe.throw(
		message or _("This fingerprint or face isn't set up for Sales One. Log in with your password."),
		frappe.AuthenticationError,
	)


def _row(doc) -> dict:
	return {
		"name": doc.name,
		"device": doc.device,
		"added": doc.creation,
		"last_used": doc.last_used,
		"credential_id": doc.credential_id,
	}


def _challenge_key(purpose: str, owner: str) -> str:
	return frappe.cache.make_key(f"sales_one:passkey:{purpose}:{owner}")


def _keep_challenge(key: str, challenge: bytes):
	frappe.cache.set(key, challenge, ex=CHALLENGE_TTL)


def _take_challenge(key: str) -> bytes | None:
	"""A challenge works once: of two answers sent together, only the one that deletes it goes on."""
	challenge = frappe.cache.get(key)
	if challenge is None or not frappe.cache.delete(key):
		return None
	return challenge
