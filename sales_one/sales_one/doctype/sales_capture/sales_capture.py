# Copyright (c) 2026, Aerele Technologies and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime


class SalesCapture(Document):
	def before_insert(self):
		# Who and when come from the server, never from the phone.
		self.user = frappe.session.user
		self.time = now_datetime()

	def validate(self):
		if not self.is_new():
			frappe.throw(_("A capture can't be changed after it is saved."))
		for row in self.items:
			if row.want in ("Bulk Enquiry", "Confirmed Order") and not row.required_date:
				frappe.throw(_("Row {0} ({1}): add the date they need it by.").format(row.idx, row.item_code))
