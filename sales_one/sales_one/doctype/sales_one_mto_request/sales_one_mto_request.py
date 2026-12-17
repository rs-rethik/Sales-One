# Copyright (c) 2026, Aerele Technologies and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class SalesOneMTORequest(Document):
	def validate(self):
		if flt(self.quantity) <= 0:
			frappe.throw(_("Quantity must be more than 0."))
