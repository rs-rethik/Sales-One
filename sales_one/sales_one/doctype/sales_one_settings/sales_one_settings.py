# Copyright (c) 2026, Aerele Technologies and contributors
# For license information, please see license.txt

from frappe.model.document import Document


class SalesOneSettings(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		deal_no_action_days: DF.Int
		lead_no_action_days: DF.Int
	# end: auto-generated types
