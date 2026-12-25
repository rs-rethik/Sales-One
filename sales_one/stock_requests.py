"""What a customer asked for on the Stock page, kept for the team: an enquiry (the fabric, colour and
quantity wanted, and whether it was supplied or lost) and a made-to-order request for the sales head.

The numbers are sales_one/stock_board.py's. A Sales Person reads and closes only their own.
"""

import math

import frappe
from frappe import _
from frappe.utils import flt, getdate, now_datetime, nowdate

from sales_one import stock_board

ENQUIRY = "Sales One Stock Enquiry"
MTO = "Sales One MTO Request"
LOST_REASONS = ("Out of stock", "Delivery time", "Price", "Other")
CLOSED = ("Supplied", "Lost")
REQUESTS_A_MINUTE = 20
MAX_LISTED = 50
MAX_NOTE = 500
ENQUIRY_FIELDS = ["name", "enquired_on", "status", "lost_reason"]
MTO_FIELDS = ["name", "requested_on", "status", "delivery_date", "deal"]
SHARED_FIELDS = ["customer", "customer_name", "fabric", "colour", "uom", "quantity", "needed_by", "note"]


def log_enquiry(user: str, line: dict, customer: str | None = None) -> str:
	"""Note what a customer asked for. `line` is {fabric, colour, quantity, needed_by, note}."""
	return _insert(ENQUIRY, {"user": user, "enquired_on": now_datetime()}, line, customer)


def request_mto(user: str, line: dict, customer: str, deal: str | None = None) -> str:
	"""Raise a made-to-order request for a customer, for a deal when it comes from one. The delivery
	date is the sales head's to give."""
	if not customer:
		frappe.throw(_("Pick the customer the made-to-order request is for."))
	head = {"user": user, "requested_on": now_datetime(), "deal": deal or None}
	return _insert(MTO, head, line, customer)


def close_enquiry(user: str, name: str, status: str, lost_reason: str | None = None) -> None:
	"""Close the user's own enquiry as Supplied, or as Lost with the reason."""
	if status not in CLOSED:
		frappe.throw(_("An enquiry closes as one of {0}.").format(", ".join(CLOSED)))
	if status == "Lost" and lost_reason not in LOST_REASONS:
		frappe.throw(_("The lost reason must be one of {0}.").format(", ".join(LOST_REASONS)))
	doc = frappe.get_doc(ENQUIRY, name)
	if doc.user != user:
		frappe.throw(_("This enquiry was logged by someone else."), frappe.PermissionError)
	if doc.status != "Open":
		frappe.throw(_("This enquiry is already closed."))
	doc.status = status
	doc.lost_reason = lost_reason if status == "Lost" else None
	# the app's own record: users have no role on it, and the owner is checked above
	doc.save(ignore_permissions=True)


def mine(user: str) -> dict:
	"""The user's latest made-to-order requests and enquiries, newest first."""
	# get_all: users have no role on these records; the filter keeps each user to their own
	return {
		"mto": frappe.get_all(
			MTO,
			filters={"user": user},
			fields=MTO_FIELDS + SHARED_FIELDS,
			order_by="requested_on desc",
			limit=MAX_LISTED,
		),
		"enquiries": frappe.get_all(
			ENQUIRY,
			filters={"user": user},
			fields=ENQUIRY_FIELDS + SHARED_FIELDS,
			order_by="enquired_on desc",
			limit=MAX_LISTED,
		),
		"lost_reasons": list(LOST_REASONS),
	}


def _insert(doctype: str, head: dict, line: dict, customer: str | None) -> str:
	if customer:
		frappe.has_permission("Customer", "read", doc=customer, throw=True)
	quantity = flt(line.get("quantity"))
	if not math.isfinite(quantity) or quantity <= 0:
		frappe.throw(_("Quantity must be more than 0."))
	row = _row(line.get("fabric"), line.get("colour"))
	needed_by = line.get("needed_by")
	if needed_by and getdate(needed_by) < getdate(nowdate()):
		frappe.throw(_("Needed By cannot be before today."))
	doc = frappe.get_doc(
		{
			"doctype": doctype,
			**head,
			"customer": customer or None,
			"fabric": row["fabric"],
			"colour": row["colour"],
			"uom": row["uom"],
			"quantity": quantity,
			"available": row["available"],
			"needed_by": needed_by or None,
			"note": (line.get("note") or "").strip()[:MAX_NOTE] or None,
		}
	)
	# the app's own record of what the user asked for: users have no role on it
	doc.insert(ignore_permissions=True)
	return doc.name


def _row(fabric: str | None, colour: str | None) -> dict:
	"""The colour row with today's numbers, so a request names stock the user can read."""
	pair = (str(fabric or ""), str(colour or ""))
	row = stock_board.rows_of([pair]).get(pair)
	if not row:
		frappe.throw(
			_("{0} in {1} is not a stock line you can see.").format(pair[0], pair[1] or _("no colour"))
		)
	return row
