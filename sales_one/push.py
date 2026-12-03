"""Web Push: Sales One's notifications reach the user's phone when the app is closed and the screen is
off (an installed app, or a browser that allowed notifications).

- The site has one VAPID key pair, made on first use and kept in Sales One Settings.
- Each phone or browser that turned Phone notifications on is a Sales One Push Device of its user.
- ``send_push(user, payload)`` is the only sender. It runs in a background job (sales_one/notify.py).
- A device the push service says is gone is removed. A device that keeps failing is turned off.

The same way as Pranera Connect's push (periskope_connector/push.py)."""

import hashlib
import importlib.util
import json
import time
from urllib.parse import urlparse

import frappe
from frappe import _
from frappe.utils import now_datetime

from sales_one import access

DEVICE = "Sales One Push Device"
SETTINGS = "Sales One Settings"
PLATFORMS = ("Android", "iPhone", "Computer")
# The browser gives the address its own push service listens on. The server posts to that address, so
# only the known push services are accepted: anything else would let a user aim the server at any host.
PUSH_SERVICES = (
	"fcm.googleapis.com",
	"push.services.mozilla.com",
	"notify.windows.com",
	"push.apple.com",
)
GONE = (403, 404, 410)  # unsubscribed, expired, or made with another key
TTL_SECONDS = 3600  # an assignment from over an hour ago is not worth waking the phone for
ATTEMPTS = 3
MAX_FAILURES = 5
DEVICES_PER_USER = 10


def available() -> bool:
	"""Whether the web push library is installed (pyproject: pywebpush)."""
	return importlib.util.find_spec("pywebpush") is not None


def public_key() -> str:
	return _keys()[0]


def _keys() -> tuple[str, str]:
	"""(public key for the browser, private key), made once per site."""
	settings = frappe.get_single(SETTINGS)
	public = settings.get("vapid_public_key")
	private = settings.get_password("vapid_private_key", raise_exception=False) if public else None
	if public and private:
		return public, private
	from cryptography.hazmat.primitives import serialization
	from frappe.utils.password import set_encrypted_password
	from py_vapid import Vapid, b64urlencode

	vapid = Vapid()
	vapid.generate_keys()
	private = b64urlencode(
		vapid.private_key.private_bytes(
			serialization.Encoding.DER, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
		)
	)
	public = b64urlencode(
		vapid.public_key.public_bytes(
			serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint
		)
	)
	# Stored directly: saving the whole settings would run their checks for an unrelated change.
	set_encrypted_password(SETTINGS, SETTINGS, private, "vapid_private_key")
	frappe.db.set_single_value(SETTINGS, "vapid_public_key", public)
	return public, private


def _hash(endpoint: str) -> str:
	return hashlib.sha256((endpoint or "").encode()).hexdigest()


def is_push_service(endpoint: str) -> bool:
	url = urlparse(endpoint or "")
	host = (url.hostname or "").lower()
	return url.scheme == "https" and any(
		host == known or host.endswith("." + known) for known in PUSH_SERVICES
	)


def register(user: str, endpoint: str, p256dh: str, auth: str, platform: str, user_agent: str = "") -> str:
	"""Save this phone or browser for the user, or refresh it when it is already known."""
	if not is_push_service(endpoint) or not p256dh or not auth:
		frappe.throw(_("This browser did not give a usable notification address."))
	key = _hash(endpoint)
	values = {
		"user": user,
		"endpoint": endpoint,
		"p256dh": p256dh,
		"auth": auth,
		"platform": platform if platform in PLATFORMS else "",
		"user_agent": (user_agent or "")[:140],
		"last_seen": now_datetime(),
		"enabled": 1,
		"failures": 0,
	}
	name = frappe.db.get_value(DEVICE, {"endpoint_hash": key})
	if name:
		# the same phone, maybe signed in as someone else now: it belongs to who uses it
		frappe.db.set_value(DEVICE, name, values)
		return name
	_drop_oldest(user)
	# A system record of the user's own device: they never open it in Desk.
	return (
		frappe.get_doc({"doctype": DEVICE, "endpoint_hash": key, **values})
		.insert(ignore_permissions=True)
		.name
	)


def _drop_oldest(user: str):
	"""Keep a user's devices bounded: old phones and reinstalled browsers pile up otherwise."""
	names = frappe.get_all(DEVICE, filters={"user": user}, order_by="last_seen desc", pluck="name")
	for name in names[DEVICES_PER_USER - 1 :]:
		frappe.db.delete(DEVICE, {"name": name})


def unregister(user: str, endpoint: str):
	if endpoint:
		frappe.db.delete(DEVICE, {"endpoint_hash": _hash(endpoint), "user": user})


def has_device(user: str) -> bool:
	return bool(frappe.db.exists(DEVICE, {"user": user, "enabled": 1}))


def on_user_update(doc, method=None):
	"""A user who is disabled or lost every Sales One role gets nothing more: their devices go."""
	if doc.name and (not doc.enabled or not access.can_use(doc.name)):
		frappe.db.delete(DEVICE, {"user": doc.name})


def send_push(user: str, payload: dict) -> frappe._dict:
	"""Send one notification to every active device of the user. Returns ``status`` (Sent, Skipped or
	Failed), ``devices`` reached and ``detail``. Meant for a background job: it waits between retries."""
	if not available():
		return _result("Skipped", detail="The pywebpush library is not installed")
	if not user or not frappe.db.get_value("User", user, "enabled") or not access.can_use(user):
		return _result("Skipped", detail="The user no longer has access")
	devices = frappe.get_all(
		DEVICE, filters={"user": user, "enabled": 1}, fields=["name", "endpoint", "p256dh", "auth"]
	)
	if not devices:
		return _result("Skipped", detail="No device has phone notifications on")
	private = _keys()[1]
	body = json.dumps(payload)
	errors = [
		error
		for error in (_send_one(device, body, private, payload.get("tag")) for device in devices)
		if error
	]
	reached = len(devices) - len(errors)
	if reached:
		return _result("Sent", devices=reached, detail="; ".join(errors)[:140])
	return _result("Failed", detail="; ".join(errors)[:140])


def _result(status: str, devices: int = 0, detail: str = "") -> frappe._dict:
	return frappe._dict(status=status, devices=devices, detail=detail)


def _send_one(device, body: str, private: str, tag: str | None) -> str | None:
	"""Send to one device, trying a temporary failure again. Returns the error, or None when it went."""
	from pywebpush import WebPushException, webpush

	# High urgency wakes a phone that is idle with its screen off (Android Doze). The topic lets the
	# push service keep only the newest of the notifications that share a tag while the phone is away.
	headers = {"Urgency": "high"}
	if tag:
		headers["Topic"] = hashlib.sha1(tag.encode(), usedforsecurity=False).hexdigest()[:32]
	error = ""
	for attempt in range(ATTEMPTS):
		if attempt:
			time.sleep(2**attempt)
		try:
			webpush(
				subscription_info={
					"endpoint": device.endpoint,
					"keys": {"p256dh": device.p256dh, "auth": device.auth},
				},
				data=body,
				vapid_private_key=private,
				vapid_claims={"sub": _contact()},
				ttl=TTL_SECONDS,
				headers=headers,
				timeout=10,
			)
		except WebPushException as e:
			status = getattr(e.response, "status_code", None)
			if status in GONE:
				frappe.db.delete(DEVICE, {"name": device.name})
				return f"device gone ({status})"
			error = f"push service answered {status}" if status else "push service not reached"
			if status and status != 429 and status < 500:
				break  # the request itself is wrong: trying again gives the same answer
		else:
			frappe.db.set_value(
				DEVICE,
				device.name,
				{"failures": 0, "last_error": "", "last_sent_on": now_datetime()},
				update_modified=False,
			)
			return None
	_count_failure(device.name, error)
	return error


def _count_failure(name: str, error: str):
	failures = (frappe.db.get_value(DEVICE, name, "failures") or 0) + 1
	frappe.db.set_value(
		DEVICE,
		name,
		{"failures": failures, "last_error": error[:140], "enabled": int(failures < MAX_FAILURES)},
		update_modified=False,
	)


def _contact() -> str:
	"""Who the push service can reach about this sender: the site's address, as VAPID asks."""
	url = frappe.utils.get_url()
	if url.startswith("https://"):
		return url
	return "mailto:" + frappe.get_hooks("app_email", app_name="sales_one")[0]
