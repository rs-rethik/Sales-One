import unittest
from unittest.mock import patch

import frappe

from sales_one import order_details


def order(**values):
	row = frappe._dict(warehouse=None)
	return frappe._dict({"owner": "Administrator", "items": [row], "sales_team": [], **values})


class TestOrderDetails(unittest.TestCase):
	def test_placeholders_are_left_out(self):
		found = order_details.of(order(po_no="PO-7", delivery_terms="-", transporter_name=" . "))
		self.assertEqual(
			(found["po_no"], found["delivery_terms"], found["transporter_name"]), ("PO-7", None, None)
		)

	def test_payment_terms_fall_back_to_the_template(self):
		for text, expected in (("-", "100% ADVANCE"), ("30 days", "30 days")):
			allowed = ["payment_terms", "payment_terms_template"]
			with patch.object(order_details, "get_permitted_fields", return_value=allowed):
				found = order_details.of(order(payment_terms=text, payment_terms_template="100% ADVANCE"))
			self.assertEqual(found["payment_terms"], expected)

	def test_a_field_the_user_may_not_read_is_left_out(self):
		with patch.object(order_details, "get_permitted_fields", return_value=["po_no"]):
			found = order_details.of(order(po_no="PO-7", contact_mobile="99999", advance_paid=500))
		self.assertEqual((found["po_no"], found["contact_mobile"], found["advance_paid"]), ("PO-7", None, 0))

	def test_an_address_as_plain_lines(self):
		html = "SUPREME VIEW,TILLERY ROAD,<br>MANGALUR<br>\nKarnataka,\nState Code: 29<br>"
		self.assertEqual(
			order_details.address(html), "SUPREME VIEW,TILLERY ROAD\nMANGALUR\nKarnataka\nState Code: 29"
		)
		self.assertIsNone(order_details.address(None))

	def test_one_warehouse_or_none(self):
		one, two = frappe._dict(warehouse="QZ-A"), frappe._dict(warehouse="QZ-B")
		self.assertEqual(order_details.of(order(items=[one, one]))["warehouse"], "QZ-A")
		self.assertIsNone(order_details.of(order(items=[one, two]))["warehouse"])

	def test_an_item_status_nobody_set_is_left_out(self):
		for status, shown in (("Not Started", None), ("Cancelled", "Cancelled")):
			row = frappe._dict(custom_item_status=status, delivery_date=None)
			self.assertEqual(order_details.line(row)["item_status"], shown)
