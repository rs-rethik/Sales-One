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

		from sales_one.sales_one.doctype.sales_one_colour.sales_one_colour import SalesOneColour

		ai_api_key: DF.Password | None
		ai_model: DF.Data | None
		colours: DF.Table[SalesOneColour]
		deal_no_action_days: DF.Int
		event_name: DF.Data | None
		item_code_prefix: DF.Data | None
		lead_no_action_days: DF.Int
		low_stock_kgs: DF.Float
		low_stock_other: DF.Float
	# end: auto-generated types

	def on_update(self):
		# the catalogue's group counts follow the item code prefix
		frappe.cache.delete_value(stock.GROUP_COUNT_KEY)
