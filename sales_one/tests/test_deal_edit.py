"""A deal's details changed after it is saved (sales_one/deal_edit.py)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from sales_one import scope
from sales_one.api import pipeline as api
from sales_one.tests.test_deal_capture import a_source, closing_date_mandatory
from sales_one.tests.test_today import make_deal
from sales_one.tests.utils import make_user

DEAL = "CRM Deal"
REP = "so.dealedit.rep@example.com"
OTHER = "so.dealedit.other@example.com"
PERSON = {"first_name": "Meena", "last_name": "Raj", "mobile_no": "+91 9876540971", "designation": "Owner"}


class TestDealEdit(FrappeTestCase):
	def setUp(self):
		frappe.db.savepoint("deal_edit_test")
		make_user(REP, "Sales One User", "Sales User")
		make_user(OTHER, "Sales One User", "Sales User")
		scope.clear()
		self.deal = make_deal(REP, "Deal Edit Test Mills")
		frappe.set_user(REP)

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="deal_edit_test")
		scope.clear()

	def saved(self, *fields):
		return frappe.db.get_value(DEAL, self.deal, fields)

	def test_only_what_changed_is_saved(self):
		closing, source = add_days(nowdate(), 20), a_source()
		values = {"expected_closure_date": closing, "source": source, "probability": 40}
		self.assertEqual(len(api.update_deal(self.deal, values)["changed"]), 3)
		self.assertEqual(
			(str(self.saved("expected_closure_date")), *self.saved("source", "probability")),
			(closing, source, 40),
		)
		self.assertEqual(api.get_deal_details(self.deal)["values"]["source"], source)
		self.assertEqual(api.update_deal(self.deal, values)["changed"], [])

	def test_a_passed_closing_date_does_not_stop_other_changes(self):
		past = add_days(nowdate(), -20)
		frappe.db.set_value(DEAL, self.deal, "expected_closure_date", past)
		api.update_deal(self.deal, {"expected_closure_date": past, "probability": 55})
		self.assertEqual(self.saved("probability"), 55)
		earlier = {"expected_closure_date": add_days(nowdate(), -5)}
		self.assertRaises(frappe.ValidationError, api.update_deal, self.deal, earlier)

	def test_a_mandatory_closing_date_cannot_be_cleared(self):
		frappe.db.set_value(DEAL, self.deal, "expected_closure_date", add_days(nowdate(), 5))
		with closing_date_mandatory():
			self.assertTrue(api.get_deal_details(self.deal)["needs_closing_date"])
			cleared = {"expected_closure_date": ""}
			self.assertRaises(frappe.ValidationError, api.update_deal, self.deal, cleared)

	def test_probability_is_a_percentage(self):
		self.assertRaises(frappe.ValidationError, api.update_deal, self.deal, {"probability": 140})

	def test_a_new_contact_becomes_the_main_one_and_the_old_one_stays(self):
		api.update_deal(self.deal, {"person": PERSON})
		first = api.get_deal_details(self.deal)["values"]["contact"]
		self.assertEqual(self.saved("lead_name", "mobile_no"), ("Meena Raj", "+91 9876540971"))
		api.update_deal(
			self.deal, {"person": {**PERSON, "first_name": "Arun", "mobile_no": "+91 9876540972"}}
		)
		details = api.get_deal_details(self.deal)
		self.assertNotEqual(details["values"]["contact"], first)
		self.assertIn(first, [row["name"] for row in details["contacts"]])
		self.assertEqual(self.saved("mobile_no"), "+91 9876540972")
		# and back again, picked from the list
		api.update_deal(self.deal, {"contact": first})
		self.assertEqual(self.saved("mobile_no"), "+91 9876540971")

	def test_a_number_already_saved_uses_that_contact(self):
		frappe.set_user("Administrator")
		saved = frappe.get_doc({"doctype": "Contact", "first_name": "Known Person"})
		saved.append("phone_nos", {"phone": "+91 98765 40971", "is_primary_mobile_no": 1})
		saved.insert()
		frappe.set_user(REP)
		result = api.update_deal(self.deal, {"person": PERSON})
		self.assertEqual(result["known"], "Known Person")
		self.assertEqual(api.get_deal_details(self.deal)["values"]["contact"], saved.name)
		self.assertFalse(frappe.db.get_value("Contact", saved.name, "designation"), "left as it was")

	def test_a_contact_the_form_did_not_offer_is_refused(self):
		frappe.set_user("Administrator")
		stranger = frappe.get_doc({"doctype": "Contact", "first_name": "Deal Edit Stranger"}).insert()
		frappe.set_user(REP)
		self.assertRaises(frappe.ValidationError, api.update_deal, self.deal, {"contact": stranger.name})

	def test_someone_elses_deal(self):
		frappe.set_user(OTHER)
		self.assertRaises(frappe.PermissionError, api.get_deal_details, self.deal)
		self.assertRaises(frappe.PermissionError, api.update_deal, self.deal, {"probability": 10})
