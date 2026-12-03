import frappe
from frappe.tests.utils import FrappeTestCase

from sales_one.phone import check_mobile


class TestMobileNumbers(FrappeTestCase):
	def test_valid_numbers_are_kept_as_typed(self):
		for number in (
			"+91 9843012345",
			"98430 12345",
			"+91 98430 12345",
			"+971 501234567",
			"+44 7911123456",
		):
			with self.subTest(number=number):
				self.assertEqual(check_mobile(f" {number} "), number)

	def test_wrong_numbers_say_why(self):
		cases = {
			"12345": "10-digit mobile",
			"+91 1234567890": "starts with 6, 7, 8 or 9",
			"+91 98430 123456": "10-digit mobile",
			"+971 5012345": "United Arab Emirates has 9 digits",
			"98430 1234a": "digits only",
			"+7 9123456789": "country code",
		}
		for number, why in cases.items():
			with self.subTest(number=number), self.assertRaisesRegex(frappe.ValidationError, why):
				check_mobile(number)
