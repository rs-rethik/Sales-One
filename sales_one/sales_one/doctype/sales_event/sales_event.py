# Copyright (c) 2026, Aerele Technologies and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate


class SalesEvent(Document):
	def validate(self):
		if getdate(self.to_date) < getdate(self.from_date):
			frappe.throw(
				_("The event can't end ({0}) before it starts ({1}).").format(
					frappe.format(self.to_date, "Date"), frappe.format(self.from_date, "Date")
				)
			)
