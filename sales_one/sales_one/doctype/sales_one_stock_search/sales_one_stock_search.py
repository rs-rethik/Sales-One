# Copyright (c) 2026, Aerele Technologies and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import add_days, nowdate


class SalesOneStockSearch(Document):
	@staticmethod
	def clear_old_logs(days: int = 180):
		table = frappe.qb.DocType("Sales One Stock Search")
		frappe.db.delete(table, filters=(table.searched_on < add_days(nowdate(), -days)))
