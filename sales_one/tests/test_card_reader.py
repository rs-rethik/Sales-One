"""Visiting card reading on the lead form (sales_one/card_reader.py). The AI is stood in for: these
tests make no paid call."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from sales_one import card_reader
from sales_one.api import capture as api
from sales_one.tests.utils import make_user

REP = "sales.one.rep@example.com"
OTHER_REP = "sales.one.other@example.com"


class TestCardReader(FrappeTestCase):
	def setUp(self):
		frappe.db.savepoint("card_test")
		make_user(REP, "Sales One User", "Sales User")
		make_user(OTHER_REP, "Sales One User", "Sales User")
		frappe.set_user(REP)
		self.photo = frappe.get_doc(
			{"doctype": "File", "file_name": "card.png", "content": b"\x89PNG fake", "is_private": 1}
		).insert()

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="card_test")

	def test_card_fields_come_from_sales_ones_own_ai(self):
		answer = {"name": "Karthik R", "company": "Karthik Tex", "mobile": "919843055501", "extra": "x"}
		with (
			patch.object(card_reader.ai, "is_set_up", return_value=True),
			patch.object(card_reader.ai, "read_image_json", return_value=answer) as read,
		):
			fields = api.read_card(self.photo.file_url)
		self.assertEqual(read.call_args.args[2], "image/png")
		self.assertEqual(
			(fields["name"], fields["company"], fields["email"]), ("Karthik R", "Karthik Tex", "")
		)
		self.assertNotIn("extra", fields)

	def test_card_reading_needs_sales_ones_ai_key(self):
		with patch.object(card_reader.ai, "is_set_up", return_value=False):
			with self.assertRaisesRegex(frappe.ValidationError, "Sales One Settings"):
				api.read_card(self.photo.file_url)

	def test_someone_elses_photo_is_refused(self):
		frappe.set_user(OTHER_REP)
		with self.assertRaisesRegex(frappe.ValidationError, "wasn't found among your uploads"):
			api.read_card(self.photo.file_url)
