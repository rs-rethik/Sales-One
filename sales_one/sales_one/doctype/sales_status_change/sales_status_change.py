# Copyright (c) 2026, Aerele Technologies and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime

from sales_one.sales_one.doctype.sales_check_in.sales_check_in import WORK_MODES, last_log


class SalesStatusChange(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		full_name: DF.Data | None
		status: DF.Literal["Field", "Office", "Customer First", "Work From Home"]
		time: DF.Datetime
		user: DF.Link
	# end: auto-generated types

	def before_insert(self):
		# Who and when come from the server, never from the phone.
		self.user = frappe.session.user
		self.time = now_datetime()

	def validate(self):
		if not self.is_new():
			frappe.throw(_("A status change can't be edited after it is saved."))
		if self.status not in WORK_MODES:
			frappe.throw(_("Choose a status: {0}.").format(", ".join(_(m) for m in WORK_MODES)))
		last = last_log(self.user, self.time.date())
		if not (last and last.log_type == "In"):
			frappe.throw(_("Start your day before you change your status."))
