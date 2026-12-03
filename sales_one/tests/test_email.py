import frappe
from frappe.tests.utils import FrappeTestCase

from sales_one.email_check import check_email

GOOD = (
	"senthil@prakashknits.in",
	"Ravi.Kumar@Gmail.com",
	"sales+orders@velan-fabrics.co.in",
	"mail@company.in",
	"9843012345@gmail.com",
)
JUNK = {
	"senthil": "isn't an email address",
	"senthil@gmail": "isn't an email address",
	"senthil@@gmail.com": "isn't an email address",
	"sen thil@gmail.com": "isn't an email address",
	"senthil..k@gmail.com": "isn't an email address",
	"ravi@gmial.com": "Did you mean ravi@gmail.com",
	"ravi@yaho.com": "Did you mean ravi@yahoo.com",
	"ravi@mailinator.com": "throwaway",
	"test@test.com": "isn't a real email",
	"na@na.com": "isn't a real email",
	"9898989898@noemail.local": "isn't a real email",
	"someone@example.com": "isn't a real email",
	"aaaa@gmail.com": "isn't a real email",
}


class TestEmailCheck(FrappeTestCase):
	def test_real_addresses_are_kept_in_small_letters(self):
		for email in GOOD:
			with self.subTest(email=email):
				self.assertEqual(check_email(f" {email} "), email.lower())
		self.assertEqual(check_email(""), "")

	def test_junk_says_why(self):
		for email, why in JUNK.items():
			with self.subTest(email=email), self.assertRaisesRegex(frappe.ValidationError, why):
				check_email(email)
