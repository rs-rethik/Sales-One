import frappe
from frappe.tests.utils import FrappeTestCase

from sales_one.api import me as me_api
from sales_one.tests.utils import make_user

REP = "so.profile.rep@example.com"
REGIONAL = "so.profile.regional@example.com"


class TestProfile(FrappeTestCase):
	def setUp(self):
		make_user(REP, "Sales One User")
		make_user(REGIONAL, "Sales One User", "Sales One Regional Manager")

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_the_profile_is_the_signed_in_users_own(self):
		frappe.set_user(REP)
		profile = me_api.get_profile()
		self.assertEqual((profile["email"], profile["role"]), (REP, "Sales Person"))
		# no Employee or Sales Person linked yet: the screen says so instead of showing blanks
		self.assertIsNone(profile["sales_person"])
		self.assertIsNone(profile["employee"])
		self.assertEqual(profile["region"], [])

	def test_a_regional_manager_is_named_so(self):
		frappe.set_user(REGIONAL)
		self.assertEqual(me_api.get_profile()["role"], "Regional Manager")

	def test_a_guest_has_no_profile(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			me_api.get_profile()
