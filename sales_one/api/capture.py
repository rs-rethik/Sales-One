"""Lead capture form API for the Sales One app. The work is in sales_one/capture.py and
sales_one/card_reader.py."""

import frappe
from frappe.rate_limiter import rate_limit

from sales_one import attendance, capture, card_reader

# looking a number up tells whether someone has it: enough for typing, too few for trying numbers
LOOKUPS_A_MINUTE = 40


@frappe.whitelist(methods=["GET"])
def get_places() -> dict:
	"""Where a capture can happen (walk-in locations, active events) and whether card reading works."""
	_require_capture_rights()
	return {**capture.places(), "can_read_cards": card_reader.available()}


@frappe.whitelist(methods=["GET"])
@rate_limit(limit=LOOKUPS_A_MINUTE, seconds=60)
def lookup(mobile: str) -> dict:
	_require_capture_rights()
	return capture.shown(capture.match(mobile))


@frappe.whitelist(methods=["POST"])
def read_card(file_url: str) -> dict:
	_require_capture_rights()
	return card_reader.read(file_url)


@frappe.whitelist(methods=["POST"])
def save_capture(values: dict, client_id: str) -> dict:
	_require_capture_rights()
	frappe.has_permission("Sales Capture", "create", throw=True)
	return capture.save(values, client_id)


def _require_capture_rights():
	"""A capture creates or updates leads and deals and opens tasks: the CRM must allow all three."""
	attendance.require_started_day()
	for doctype in ("CRM Lead", "CRM Deal", "CRM Task"):
		frappe.has_permission(doctype, "create", throw=True)
