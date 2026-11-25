"""Search API for the Sales One app. The work is in sales_one/search.py."""

import frappe

from sales_one import attendance, search


@frappe.whitelist(methods=["GET"])
def search_everything(text: str) -> dict:
	attendance.require_started_day()
	return search.everything(text)


@frappe.whitelist(methods=["GET"])
def find_by_mobile(mobile: str) -> list[dict]:
	attendance.require_started_day()
	return search.by_mobile(mobile)
