# Copyright (c) 2026, Aerele Technologies and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, now_datetime


class SalesOneStockEnquiry(Document):
	def validate(self):
		if flt(self.quantity) <= 0:
			frappe.throw(_("Quantity must be more than 0."))
		if self.status == "Lost" and not self.lost_reason:
			frappe.throw(_("Lost Reason is needed to close an enquiry as Lost."))
		if self.status != "Lost":
			self.lost_reason = None
		if self.status == "Open":
			self.closed_on = None
		elif not self.closed_on:
			self.closed_on = now_datetime()
