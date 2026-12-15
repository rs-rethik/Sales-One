# Copyright (c) 2026, Aerele Technologies and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

from sales_one import stock


class SalesOneSettings(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		ai_api_key: DF.Password | None
		ai_model: DF.Data | None
		event_name: DF.Data | None
		item_code_prefix: DF.Data | None
	# end: auto-generated types

	def on_update(self):
		# the catalogue's group counts follow the item code prefix
		frappe.cache.delete_value(stock.GROUP_COUNT_KEY)
