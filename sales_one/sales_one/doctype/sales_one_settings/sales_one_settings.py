# Copyright (c) 2026, Aerele Technologies and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from sales_one import mail, meta_lead_email, stock


class SalesOneSettings(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		deal_no_action_days: DF.Int
		lead_no_action_days: DF.Int
	# end: auto-generated types

	def validate(self):
		seen = set()
		for row in self.mailboxes:
			if (row.email_account, row.user) in seen:
				frappe.throw(
					_("Mailboxes row {0}: {1} already has {2}.").format(row.idx, row.user, row.email_account)
				)
			seen.add((row.email_account, row.user))
		meta_lead_email.validate_settings(self)

	def on_update(self):
		# who reads which mailbox is cached (sales_one/mail.py)
		mail.clear_access()
		# the catalogue's group counts follow the item code prefix
		frappe.cache.delete_value(stock.GROUP_COUNT_KEY)
