import frappe
from frappe.tests.utils import FrappeTestCase

from sales_one import passkey
from sales_one.api import passkey as passkey_api
from sales_one.tests.passkey_phone import Phone
from sales_one.tests.utils import make_user

REP = "so.passkey.rep@example.com"
OTHER = "so.passkey.other@example.com"


class LoginRecorder:
	"""Stands in for Frappe's LoginManager, which needs an HTTP request: it notes who logged in."""

	user = None

	def login_as(self, user):
		self.user = user


class TestPasskey(FrappeTestCase):
	def setUp(self):
		make_user(REP, "Sales One User")
		make_user(OTHER, "Sales One User")
		self.login = LoginRecorder()
		self.real_login_manager = getattr(frappe.local, "login_manager", None)
		frappe.local.login_manager = self.login
		self.phone = Phone(*passkey.relying_party())

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.local.login_manager = self.real_login_manager

	def add_passkey(self, user=REP, phone=None):
		frappe.set_user(user)
		phone = phone or self.phone
		row = passkey_api.add_passkey(phone.create(passkey_api.get_registration_options()), "Pixel 8")
		frappe.set_user("Guest")
		return row

	def sign_in(self, phone=None, **answer):
		start = passkey_api.get_login_options()
		passkey_api.log_in(start["token"], (phone or self.phone).sign_in(start["options"], **answer))

	def test_a_phone_adds_a_passkey_then_logs_in_with_it(self):
		row = self.add_passkey()
		self.sign_in()

		self.assertEqual(self.login.user, REP)
		saved = frappe.get_doc(passkey.PASSKEY, row["name"])
		self.assertEqual((saved.user, saved.device, saved.sign_count), (REP, "Pixel 8", 1))
		self.assertTrue(saved.last_used)

	def test_a_challenge_works_once(self):
		self.add_passkey()
		start = passkey_api.get_login_options()
		answer = self.phone.sign_in(start["options"])
		passkey_api.log_in(start["token"], answer)
		with self.assertRaises(frappe.AuthenticationError):
			passkey_api.log_in(start["token"], answer)

	def test_a_tap_without_finger_or_face_is_refused(self):
		self.add_passkey()
		with self.assertRaises(frappe.AuthenticationError):
			self.sign_in(verified=False)
		self.assertIsNone(self.login.user)

	def test_a_copied_key_is_refused_when_its_counter_goes_back(self):
		self.add_passkey()
		self.sign_in(counter=5)
		with self.assertRaises(frappe.AuthenticationError):
			self.sign_in(counter=3)

	def test_another_sites_answer_is_refused(self):
		self.add_passkey()
		# the same phone, answering a look-alike site that passed on the site's challenge
		self.phone.origin = "https://pranera-login.example"
		with self.assertRaises(frappe.AuthenticationError):
			self.sign_in()
		self.assertIsNone(self.login.user)

	def test_a_broken_answer_is_refused(self):
		self.add_passkey()
		start = passkey_api.get_login_options()
		answer = self.phone.sign_in(start["options"])
		answer["response"]["authenticatorData"] = "not-bytes!"
		with self.assertRaises(frappe.AuthenticationError):
			passkey_api.log_in(start["token"], answer)

	def test_a_passkey_the_site_does_not_know_is_refused(self):
		with self.assertRaises(frappe.AuthenticationError):
			self.sign_in()

	def test_a_disabled_user_cannot_log_in(self):
		self.add_passkey()
		frappe.db.set_value("User", REP, "enabled", 0)
		with self.assertRaises(frappe.AuthenticationError):
			self.sign_in()
		self.assertIsNone(self.login.user)

	def test_users_see_and_remove_only_their_own_passkeys(self):
		mine = self.add_passkey()
		theirs = self.add_passkey(user=OTHER, phone=Phone(*passkey.relying_party()))

		frappe.set_user(REP)
		self.assertEqual([row["name"] for row in passkey_api.get_passkeys()], [mine["name"]])
		with self.assertRaises(frappe.ValidationError):
			passkey_api.remove_passkey(theirs["name"])
		passkey_api.remove_passkey(mine["name"])
		self.assertFalse(frappe.db.exists(passkey.PASSKEY, mine["name"]))
		self.assertTrue(frappe.db.exists(passkey.PASSKEY, theirs["name"]))

	def unlock(self, user, phone=None):
		frappe.set_user(user)
		options = passkey_api.get_confirm_options("unlock")
		passkey_api.unlock((phone or self.phone).sign_in(options))

	def test_the_app_unlocks_with_the_users_own_passkey(self):
		row = self.add_passkey()
		self.unlock(REP)
		self.assertTrue(frappe.db.get_value(passkey.PASSKEY, row["name"], "last_used"))
		self.assertIsNone(self.login.user)  # an unlock starts no new session

	def test_the_app_does_not_unlock_with_someone_elses_passkey(self):
		self.add_passkey()
		with self.assertRaises(frappe.AuthenticationError):
			self.unlock(OTHER)

	def test_a_guest_cannot_add_a_passkey(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			passkey_api.get_registration_options()
