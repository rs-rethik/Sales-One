"""Create API for Sales One's create sheet (the plus button). The work is in sales_one/create.py."""

import frappe

from sales_one import attendance, create


@frappe.whitelist(methods=["GET"])
def get_options() -> dict:
	attendance.require_started_day()
	return create.options()


@frappe.whitelist(methods=["GET"])
def lookup_mobile(mobile: str) -> dict:
	"""Open records and ERPNext customers with this number, for filling the lead form."""
	attendance.require_started_day()
	frappe.has_permission("CRM Lead", "create", throw=True)
	return create.lookup(mobile)


@frappe.whitelist(methods=["GET"])
def search_organizations(text: str | None = None) -> list[dict]:
	attendance.require_started_day()
	frappe.has_permission("CRM Organization", "read", throw=True)
	return create.organizations(text)


@frappe.whitelist(methods=["POST"])
def create_lead(values: dict) -> dict:
	_require("CRM Lead")
	return create.lead(values)


@frappe.whitelist(methods=["POST"])
def create_deal(values: dict) -> dict:
	_require("CRM Deal")
	return create.deal(values)


@frappe.whitelist(methods=["POST"])
def create_quotation(values: dict) -> dict:
	_require("Quotation", "submit")
	return create.quotation(values)


@frappe.whitelist(methods=["POST"])
def create_follow_up(values: dict) -> dict:
	_require("CRM Task")
	return create.follow_up(values)


@frappe.whitelist(methods=["POST"])
def create_expense(values: dict) -> dict:
	_require("Expense Claim")
	return create.expense(values)


def _require(doctype: str, right: str = "create"):
	attendance.require_started_day()
	frappe.has_permission(doctype, "create", throw=True)
	if right != "create":
		frappe.has_permission(doctype, right, throw=True)
