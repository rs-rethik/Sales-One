"""Visiting card reading for the Sales One lead form. The work is in sales_one/card_reader.py."""

import frappe

from sales_one import access, card_reader

# looking a number up tells whether someone has it: enough for typing, too few for trying numbers
LOOKUPS_A_MINUTE = 40


@frappe.whitelist(methods=["POST"])
def read_card(file_url: str) -> dict:
	access.require_user()
	frappe.has_permission("CRM Lead", "create", throw=True)
	return card_reader.read(file_url)
