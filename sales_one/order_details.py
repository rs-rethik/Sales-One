"""What a salesperson asks about a Sales Order besides its items: dates, the customer's PO, terms, who sold
it, the contact and the addresses. Only what is filled in, and only fields the user may read."""

import re

import frappe
from frappe.model import get_permitted_fields
from frappe.utils import flt, strip_html

from sales_one.pipeline_filters import full_names

SALES_ORDER = "Sales Order"
TEXTS = (
	"po_no",
	"delivery_terms",
	"delivery_to",
	"transporter_name",
	"packing_type",
	"contact_display",
	"contact_mobile",
)
DATES = ("transaction_date", "delivery_date", "po_date")
ADDRESSES = {"billing_address": "address_display", "delivery_address": "shipping_address"}
# an item's status until somebody changes it
UNTOUCHED = "Not Started"


def of(doc) -> dict:
	"""``doc``: a Sales Order the user may read."""
	allowed = set(get_permitted_fields(SALES_ORDER, permission_type="read"))

	def value(field):
		return doc.get(field) if field in allowed else None

	people = full_names([doc.owner, value("submitted_by")])
	return {
		**{field: filled(value(field)) for field in TEXTS},
		**{field: value(field) for field in DATES},
		**{key: address(value(field)) for key, field in ADDRESSES.items()},
		"payment_terms": filled(value("payment_terms")) or value("payment_terms_template"),
		"warehouse": _warehouse(doc),
		"advance_paid": flt(value("advance_paid")),
		"per_billed": flt(value("per_billed")),
		"sales_people": [row.sales_person for row in doc.get("sales_team") or []],
		"made_by": people.get(doc.owner) or doc.owner,
		"submitted_by": people.get(value("submitted_by")),
	}


def line(row) -> dict:
	"""One order line's own details, for the order's items."""
	status = row.get("custom_item_status")
	return {
		"color": filled(row.get("color")),
		"width": filled(row.get("width")),
		"delivery_date": row.delivery_date,
		"item_status": status if status != UNTOUCHED else None,
	}


def filled(text) -> str | None:
	"""The text, or None for a mandatory field filled with a dash or a dot."""
	text = str(text or "").strip()
	return text if re.search(r"\w", text) else None


def address(html: str | None) -> str | None:
	"""ERPNext's formatted address as plain lines."""
	lines = [strip_html(part).strip(" ,\n") for part in re.split(r"<br\s*/?>|\n", html or "")]
	return "\n".join(part for part in lines if part) or None


def _warehouse(doc) -> str | None:
	"""The warehouse the order ships from, when all its lines ship from one."""
	codes = {row.warehouse for row in doc.get("items") if row.warehouse}
	if len(codes) != 1:
		return None
	code = codes.pop()
	return frappe.db.get_value("Warehouse", code, "warehouse_name") or code
