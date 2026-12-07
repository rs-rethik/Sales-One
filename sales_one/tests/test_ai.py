"""Sales One's own AI (sales_one/ai.py) and the Fix button (sales_one/fix.py). The AI is stood in for:
these tests make no paid call."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from sales_one.tests.utils import ai_answers, make_user

REP = "sales.one.ai@example.com"


class TestAI(FrappeTestCase):
	def setUp(self):
		self.addCleanup(frappe.set_user, "Administrator")
		make_user(REP, "Sales One User", "Sales User")
		frappe.set_user(REP)

	def test_fix_returns_the_corrected_text(self):
		from sales_one.api import ai

		with ai_answers({"text": "Please send the 34s sample tomorrow."}) as call:
			self.assertEqual(
				ai.fix_text("pls send the 34s sampel tmrw", "whatsapp"),
				"Please send the 34s sample tomorrow.",
			)
		self.assertEqual(call.call_args.args[1], "pls send the 34s sampel tmrw")

	def test_a_fix_that_changes_a_number_is_refused(self):
		from sales_one.api import ai

		with ai_answers({"text": "The rate is 265 per kg."}), self.assertRaises(frappe.ValidationError):
			ai.fix_text("the rate is 262 per kg", "email")

	def test_fix_checks_the_text_and_channel_before_any_call(self):
		from sales_one.api import ai

		with ai_answers({"text": "x"}) as call:
			for text, channel in (("  ", "whatsapp"), ("x" * 4097, "whatsapp"), ("hello", "sms")):
				with self.assertRaises(frappe.ValidationError):
					ai.fix_text(text, channel)
		call.assert_not_called()

	def test_without_a_key_the_ai_is_not_called(self):
		from sales_one import ai

		with patch("sales_one.ai._key", return_value=None):
			self.assertFalse(ai.is_set_up())
			with self.assertRaises(frappe.ValidationError):
				ai.complete_json("system", "user", {"type": "object"})

	def test_a_user_without_sales_one_is_refused(self):
		frappe.set_user("Administrator")
		make_user("sales.one.ai.norole@example.com", "Sales User")
		frappe.set_user("sales.one.ai.norole@example.com")
		from sales_one.api import ai

		with ai_answers({"text": "Hello."}), self.assertRaises(frappe.PermissionError):
			ai.fix_text("hello", "whatsapp")

	def test_numbers_are_compared_as_written_values(self):
		from sales_one.ai import numbers_in

		self.assertEqual(numbers_in("₹1,250.00 for 20 kg, 3 bags"), {"1250", "20"})
