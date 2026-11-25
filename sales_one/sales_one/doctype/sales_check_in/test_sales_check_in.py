# Copyright (c) 2026, Aerele Technologies and Contributors
# See license.txt

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, now_datetime

from sales_one.api import attendance as api

HERE = {"latitude": 11.1085, "longitude": 77.3411, "accuracy": 25, "device_time": "2026-11-18 09:02:10"}
REP = "sales.one.rep@example.com"
OTHER_REP = "sales.one.other@example.com"
MANAGER = "sales.one.manager@example.com"


def make_user(email: str, *roles: str) -> str:
	if not frappe.db.exists("User", email):
		frappe.get_doc(
			{"doctype": "User", "email": email, "first_name": email.split("@")[0], "send_welcome_email": 0}
		).insert(ignore_permissions=True)
	frappe.get_doc("User", email).add_roles(*roles)
	return email


class TestSalesCheckIn(FrappeTestCase):
	def setUp(self):
		# FrappeTestCase in Frappe 15 rolls back once per class: undo each test's records here.
		frappe.db.savepoint("sales_check_in_test")
		make_user(REP, "Sales One User", "Sales User")
		make_user(OTHER_REP, "Sales One User", "Sales User")
		make_user(MANAGER, "Sales One Manager")
		frappe.set_user(REP)

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="sales_check_in_test")

	def start_day(self, client_id="start-1", **kwargs):
		values = {"location": HERE, "client_id": client_id, **kwargs}
		return api.check_in(**values)

	def test_check_in_records_server_time_and_user(self):
		before = now_datetime()
		state = self.start_day()

		doc = frappe.get_doc("Sales Check In", {"client_id": "start-1"})
		self.assertEqual(doc.user, REP)
		self.assertEqual(doc.log_type, "In")
		self.assertGreaterEqual(doc.time, before.replace(microsecond=0))
		self.assertEqual(str(doc.device_time), "2026-11-18 09:02:10")
		self.assertEqual((doc.latitude, doc.longitude, doc.accuracy), (11.1085, 77.3411, 25))
		self.assertEqual(state["state"], "on_duty")

	def test_status_follows_the_day(self):
		self.assertEqual(api.get_status()["state"], "not_started")
		self.start_day()
		self.assertEqual(api.get_status()["state"], "on_duty")
		api.check_out(location=HERE, client_id="end-1")
		self.assertEqual(api.get_status()["state"], "ended")

	def test_second_check_in_is_refused(self):
		self.start_day()
		with self.assertRaisesRegex(frappe.ValidationError, "already started your day"):
			self.start_day(client_id="start-2")

	def test_check_out_needs_a_check_in(self):
		with self.assertRaisesRegex(frappe.ValidationError, "Start your day"):
			api.check_out(location=HERE, client_id="end-1")

	def test_yesterdays_open_day_does_not_block_today(self):
		self.start_day()
		frappe.db.set_value("Sales Check In", {"client_id": "start-1"}, "time", add_days(now_datetime(), -1))
		self.assertEqual(self.start_day(client_id="start-2")["state"], "on_duty")

	def test_retry_with_same_client_id_saves_once(self):
		self.start_day()
		self.start_day()
		self.assertEqual(frappe.db.count("Sales Check In", {"user": REP}), 1)

	@patch.dict(frappe.conf, {"sales_one_location_optional": 0})
	def test_location_is_required(self):
		for location in ({}, {"latitude": "11.1", "longitude": "77.3"}, {"latitude": 0, "longitude": 0}):
			with self.subTest(location=location), self.assertRaisesRegex(frappe.ValidationError, "location"):
				api.check_in(location=location, client_id="no-gps")

	def test_location_can_be_optional_by_site_config(self):
		with patch.dict(frappe.conf, {"sales_one_location_optional": 1}):
			state = api.check_in(location={}, client_id="no-gps")
		self.assertEqual(state["state"], "on_duty")
		doc = frappe.get_doc("Sales Check In", {"client_id": "no-gps"})
		self.assertEqual((doc.latitude, doc.longitude), (0, 0))

	def test_location_must_be_a_real_place(self):
		with self.assertRaisesRegex(frappe.ValidationError, "not a real place"):
			api.check_in(location={"latitude": 95, "longitude": 77}, client_id="bad")

	def test_day_starts_in_the_office(self):
		state = self.start_day()
		self.assertEqual(state["work_mode"], "Office")
		self.assertEqual(
			frappe.db.get_value("Sales Check In", {"client_id": "start-1"}, "work_mode"), "Office"
		)

	def test_check_in_cannot_be_changed(self):
		self.start_day()
		frappe.set_user("Administrator")
		doc = frappe.get_doc("Sales Check In", {"client_id": "start-1"})
		doc.note = "Changed later"
		with self.assertRaisesRegex(frappe.ValidationError, "can't be changed"):
			doc.save()

	def test_reps_see_only_their_own_check_ins(self):
		self.start_day()
		frappe.set_user(OTHER_REP)
		self.start_day(client_id="other-1")

		self.assertEqual(frappe.get_list("Sales Check In", pluck="user"), [OTHER_REP])
		frappe.set_user(MANAGER)
		# Only this test's users: the site may hold real check-ins too.
		mine = {"user": ["in", [REP, OTHER_REP]]}
		self.assertCountEqual(frappe.get_list("Sales Check In", filters=mine, pluck="user"), [REP, OTHER_REP])

	def test_users_without_the_role_are_refused(self):
		frappe.set_user("Administrator")
		frappe.set_user(make_user("sales.one.outsider@example.com", "Sales User"))
		with self.assertRaises(frappe.PermissionError):
			api.get_status()
