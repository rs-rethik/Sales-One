import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils.password import check_password, update_password

from sales_one import passkey
from sales_one.api import passkey as passkey_api
from sales_one.api import password as password_api
from sales_one.tests.passkey_phone import Phone
from sales_one.tests.utils import make_user

REP = "so.password.rep@example.com"
OTHER = "so.password.other@example.com"
OLD = "Kovai-Mills-2024!"
NEW = "Tiruppur-Looms-2026!"


class TestChangePassword(FrappeTestCase):
	def setUp(self):
		for user in (REP, OTHER):
			make_user(user, "Sales One User")
			update_password(user, OLD)
		self.phone = Phone(*passkey.relying_party())

	def tearDown(self):
		frappe.set_user("Administrator")

	def add_passkey(self, user=REP):
		frappe.set_user(user)
		passkey_api.add_passkey(self.phone.create(passkey_api.get_registration_options()), "Pixel 8")

	def assertPassword(self, user, password):
		self.assertEqual(check_password(user, password), user)

	def test_the_current_password_changes_it(self):
		frappe.set_user(REP)
		password_api.change_password(NEW, old_password=OLD)
		self.assertPassword(REP, NEW)
		self.assertEqual(
			str(frappe.db.get_value("User", REP, "last_password_reset_date")), frappe.utils.today()
		)

	def test_a_wrong_current_password_changes_nothing(self):
		frappe.set_user(REP)
		with self.assertRaises(frappe.ValidationError):
			password_api.change_password(NEW, old_password="not-my-password")
		self.assertPassword(REP, OLD)

	def test_the_fingerprint_changes_it(self):
		self.add_passkey()
		options = passkey_api.get_confirm_options("password")
		password_api.change_password(NEW, credential=self.phone.sign_in(options))
		self.assertPassword(REP, NEW)

	def test_an_app_lock_answer_does_not_change_it(self):
		self.add_passkey()
		options = passkey_api.get_confirm_options("unlock")
		with self.assertRaises(frappe.AuthenticationError):
			password_api.change_password(NEW, credential=self.phone.sign_in(options))
		self.assertPassword(REP, OLD)

	def test_someone_elses_fingerprint_does_not_change_it(self):
		self.add_passkey(REP)
		frappe.set_user(OTHER)
		options = passkey_api.get_confirm_options("password")
		with self.assertRaises(frappe.AuthenticationError):
			password_api.change_password(NEW, credential=self.phone.sign_in(options))
		self.assertPassword(OTHER, OLD)

	def test_it_needs_a_proof(self):
		frappe.set_user(REP)
		with self.assertRaises(frappe.ValidationError):
			password_api.change_password(NEW)
		self.assertPassword(REP, OLD)

	def test_the_same_password_is_refused(self):
		frappe.set_user(REP)
		with self.assertRaises(frappe.ValidationError):
			password_api.change_password(OLD, old_password=OLD)

	def test_a_guest_cannot_change_a_password(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			password_api.change_password(NEW, old_password=OLD)
