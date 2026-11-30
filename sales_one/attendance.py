"""Start and end of a sales person's day: what the Sales One check-in screens read and write.

Check-ins are Sales Check In records, kept apart from HRMS Employee Checkin (biometric devices
write those). The doctype's controller holds the rules; this module turns the phone's values into a
record and reports the day's state.
"""

import frappe
from frappe import _
from frappe.query_builder import Order
from frappe.utils import get_datetime, nowdate

from sales_one import access
from sales_one.sales_one.doctype.sales_check_in.sales_check_in import last_log

PLAN_MAX_LENGTH = 500
# The status a day starts with; the user changes it from the status menu at the top.
STARTING_STATUS = "Office"


def status(user: str) -> dict:
	"""Today's state for the user: not started, on duty, or ended."""
	last = last_log(user, nowdate())
	if not last:
		return {"state": "not_started"}
	if last.log_type == "Out":
		return {"state": "ended", "ended_at": str(last.time)}
	change = _latest_status_change(user, last.time)
	return {
		"state": "on_duty",
		"since": str(last.time),
		"work_mode": change.status if change else last.work_mode,
		"status_since": str(change.time if change else last.time),
	}


def require_started_day():
	"""Sales One is open while the user is on duty: its screens and their actions wait until the day has
	started, and close again once it has ended (Pranera Connect, a separate app, stays open). Starting
	the day again reopens them."""
	access.require_user()
	state = status(frappe.session.user)["state"]
	if state == "not_started":
		frappe.throw(_("Start your day first: check in on Sales One, then the app opens."))
	if state == "ended":
		frappe.throw(_("Your day has ended. Start it again on Sales One to keep working here."))


def check_in(location: dict, client_id: str) -> dict:
	return _record("In", location, client_id, {"work_mode": STARTING_STATUS})


def set_status(new_status: str) -> dict:
	"""Change the user's status for the rest of the day; every change is kept."""
	user = frappe.session.user
	current = status(user)
	if current["state"] != "on_duty":
		frappe.throw(_("Start your day before you change your status."))
	if new_status != current.get("work_mode"):
		frappe.get_doc({"doctype": "Sales Status Change", "status": new_status}).insert()
	return status(user)


def check_out(location: dict, client_id: str, note: str | None) -> dict:
	return _record("Out", location, client_id, {"note": _short_text(note)})


def _record(log_type: str, location: dict, client_id: str, values: dict) -> dict:
	user = frappe.session.user
	# A retry of a check-in that already reached the server: report the day as it is.
	if not frappe.db.exists("Sales Check In", {"client_id": client_id, "user": user}):
		doc = frappe.new_doc("Sales Check In")
		doc.update({"log_type": log_type, "client_id": client_id, **values, **_location_fields(location)})
		doc.insert()
	return status(user)


def _latest_status_change(user: str, since):
	change = frappe.qb.DocType("Sales Status Change")
	rows = (
		frappe.qb.from_(change)
		.select(change.status, change.time)
		.where((change.user == user) & (change.time >= since))
		.orderby(change.time, order=Order.desc)
		.orderby(change.creation, order=Order.desc)
		.limit(1)
	).run(as_dict=True)
	return rows[0] if rows else None


def _location_fields(location: dict) -> dict:
	"""Only the numbers we expect from the phone; anything else is dropped and the controller asks again."""
	return {
		"latitude": _number(location.get("latitude")),
		"longitude": _number(location.get("longitude")),
		"accuracy": _number(location.get("accuracy")),
		"device_time": _device_time(location.get("device_time")),
	}


def _number(value) -> float | None:
	if isinstance(value, bool) or not isinstance(value, int | float):
		return None
	return float(value)


def _device_time(value) -> str | None:
	if not isinstance(value, str) or not value:
		return None
	try:
		return str(get_datetime(value))
	except (ValueError, TypeError, OverflowError):
		return None


def _short_text(value: str | None) -> str | None:
	value = (value or "").strip()
	return value[:PLAN_MAX_LENGTH] or None
