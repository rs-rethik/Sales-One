# Copyright (c) 2026, Aerele Technologies and Contributors
# See license.txt

import frappe
from frappe.tests.utils import FrappeTestCase

from sales_one.api import attendance as api
from sales_one.sales_one.doctype.sales_check_in.test_sales_check_in import HERE, make_user

REP = "sales.one.rep@example.com"
OTHER_REP = "sales.one.other@example.com"
MANAGER = "sales.one.manager@example.com"


class TestSalesStatusChange(FrappeTestCase):
	def setUp(self):
		frappe.db.savepoint("status_change_test")
		make_user(REP, "Sales One User", "Sales User")
		make_user(OTHER_REP, "Sales One User", "Sales User")
		make_user(MANAGER, "Sales One Manager")
		frappe.set_user(REP)

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="status_change_test")

	def test_status_changes_during_the_day_are_kept(self):
		api.check_in(location=HERE, client_id="start-1")
		api.set_status("Field")
		state = api.set_status("Customer First")

		self.assertEqual(state["work_mode"], "Customer First")
		history = frappe.get_all(
			"Sales Status Change", filters={"user": REP}, pluck="status", order_by="time asc, creation asc"
		)
		self.assertEqual(history, ["Field", "Customer First"])

	def test_picking_the_same_status_again_saves_nothing(self):
		api.check_in(location=HERE, client_id="start-1")
		api.set_status("Office")
		self.assertEqual(frappe.db.count("Sales Status Change", {"user": REP}), 0)

	def test_status_needs_a_started_day(self):
		with self.assertRaisesRegex(frappe.ValidationError, "Start your day"):
			api.set_status("Field")
		api.check_in(location=HERE, client_id="start-1")
		api.check_out(location=HERE, client_id="end-1")
		with self.assertRaisesRegex(frappe.ValidationError, "Start your day"):
			api.set_status("Field")

	def test_status_must_be_known(self):
		api.check_in(location=HERE, client_id="start-1")
		with self.assertRaisesRegex(frappe.ValidationError, "Choose a status"):
			api.set_status("Holiday")

	def test_reps_see_only_their_own_changes(self):
		api.check_in(location=HERE, client_id="start-1")
		api.set_status("Field")
		frappe.set_user(OTHER_REP)
		api.check_in(location=HERE, client_id="start-2")
		api.set_status("Work From Home")

		self.assertEqual(frappe.get_list("Sales Status Change", pluck="user"), [OTHER_REP])
		frappe.set_user(MANAGER)
		mine = {"user": ["in", [REP, OTHER_REP]]}
		self.assertCountEqual(
			frappe.get_list("Sales Status Change", filters=mine, pluck="user"), [REP, OTHER_REP]
		)
