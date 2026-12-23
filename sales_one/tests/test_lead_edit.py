"""A lead's details changed after it is saved (sales_one/lead_edit.py)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from sales_one import scope
from sales_one.api import pipeline as api
from sales_one.create import EVENT_FIELD, EVENT_SOURCE
from sales_one.gstin import FIELD as GSTIN_FIELD
from sales_one.tests.test_scope import NORTH_ONE, NORTH_TWO, SOUTH_ONE, make_hierarchy, make_lead
from sales_one.tests.test_today import make_deal

LEAD = "CRM Lead"
MOBILE = "+91 9876540081"
OTHER_MOBILE = "+91 9876540082"
GSTIN = "33ABCDE1234F1Z5"


class TestLeadEdit(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		# the made-up sales team is slow to make: once, taken back with the class
		make_hierarchy()

	def setUp(self):
		frappe.db.savepoint("lead_edit_test")
		scope.clear()
		self.lead = make_lead("Edit", NORTH_ONE, "SO North City")
		self.set_saved(first_name="Edit", last_name="Me", mobile_no=MOBILE, job_title="N/A")
		frappe.set_user(NORTH_ONE)

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="lead_edit_test")
		scope.clear()

	def set_saved(self, **values):
		"""What the lead has from before, past the checks of today's forms."""
		frappe.db.set_value(LEAD, self.lead, values)

	def saved(self, *fields):
		return frappe.db.get_value(LEAD, self.lead, fields)

	def test_the_form_starts_with_the_saved_details(self):
		details = api.get_lead_details(self.lead)
		self.assertEqual(details["territory"], "SO North City")
		self.assertEqual(details["values"]["first_name"], "Edit Me")
		self.assertEqual(details["values"]["mobile_no"], MOBILE)
		self.assertEqual(details["values"]["job_title"], "", "N/A stands for no job title")

	def test_the_owner_changes_the_details(self):
		result = api.update_lead(
			self.lead,
			{"first_name": "Senthil Kumar", "job_title": "Buyer", "email": "senthil@velanfabrics.in"},
		)
		self.assertEqual(result["changed"], ["email", "first_name", "job_title"])
		self.assertEqual(
			self.saved("first_name", "last_name", "lead_name", "job_title", "email", "mobile_no"),
			("Senthil Kumar", None, "Senthil Kumar", "Buyer", "senthil@velanfabrics.in", MOBILE),
		)

	def test_a_teammate_of_the_region_can_edit_and_the_owner_stays(self):
		frappe.set_user(NORTH_TWO)
		api.update_lead(self.lead, {"job_title": "Buyer"})
		self.assertEqual(self.saved("job_title", "lead_owner"), ("Buyer", NORTH_ONE))

	def test_a_sales_person_of_another_region_cannot(self):
		frappe.set_user(SOUTH_ONE)
		with self.assertRaises(frappe.PermissionError):
			api.get_lead_details(self.lead)
		with self.assertRaises(frappe.PermissionError):
			api.update_lead(self.lead, {"job_title": "Buyer"})
		self.assertEqual(self.saved("job_title"), "N/A")

	def test_a_lead_that_is_a_deal_is_closed(self):
		self.set_saved(converted=1)
		with self.assertRaises(frappe.ValidationError):
			api.get_lead_details(self.lead)
		with self.assertRaises(frappe.ValidationError):
			api.update_lead(self.lead, {"job_title": "Buyer"})

	def test_a_number_on_an_open_deal_saves_nothing(self):
		self.put_on_deal(OTHER_MOBILE)
		# another open lead with the number must not hide the deal
		frappe.db.set_value(
			LEAD, make_lead("Same Number", NORTH_ONE, "SO North City"), "mobile_no", OTHER_MOBILE
		)
		result = api.update_lead(self.lead, {"mobile_no": OTHER_MOBILE, "first_name": "New Name"})
		self.assertEqual(result["existing"]["kind"], "deal")
		self.assertEqual(self.saved("mobile_no", "first_name"), (MOBILE, "Edit"))

	def test_the_leads_own_number_written_another_way_is_no_new_number(self):
		self.put_on_deal(MOBILE)
		result = api.update_lead(self.lead, {"mobile_no": "+91 98765 40081"})
		self.assertNotIn("existing", result)

	def test_a_number_on_another_lead_is_saved(self):
		frappe.db.set_value(
			LEAD, make_lead("Same Number", NORTH_TWO, "SO North City"), "mobile_no", OTHER_MOBILE
		)
		api.update_lead(self.lead, {"mobile_no": OTHER_MOBILE})
		self.assertEqual(self.saved("mobile_no"), OTHER_MOBILE)

	def test_old_values_that_are_not_changed_never_stop_a_save(self):
		self.set_saved(mobile_no="12345", email="na@na.com")
		values = api.get_lead_details(self.lead)["values"]
		result = api.update_lead(self.lead, {**values, "job_title": "Buyer"})
		self.assertEqual(result["changed"], ["job_title"])
		self.assertEqual(self.saved("mobile_no", "email"), ("12345", "na@na.com"))

	def test_wrong_values_are_refused(self):
		for values in (
			{"first_name": " "},
			{"mobile_no": "12345"},
			{"mobile_no": ""},
			{"email": "test@test.com"},
			{"gstin": "33ABC"},
			{"source": "No Such Source"},
			{"lead_temperature": "Boiling"},
		):
			with self.subTest(values=values), self.assertRaises(frappe.ValidationError):
				api.update_lead(self.lead, values)

	def test_only_the_forms_own_fields_are_taken(self):
		result = api.update_lead(
			self.lead, {"lead_owner": NORTH_TWO, "territory": "SO South", "status": "Junk"}
		)
		self.assertEqual(result["changed"], [])
		self.assertEqual(self.saved("lead_owner", "territory"), (NORTH_ONE, "SO North City"))

	def test_the_gstin_is_set_and_cleared(self):
		if not frappe.get_meta(LEAD).has_field(GSTIN_FIELD):
			self.skipTest("the site has no GSTIN field on a lead")
		api.update_lead(self.lead, {"gstin": GSTIN.lower()})
		self.assertEqual(self.saved(GSTIN_FIELD), GSTIN)
		api.update_lead(self.lead, {"gstin": ""})
		self.assertFalse(self.saved(GSTIN_FIELD))

	def test_the_event_goes_with_its_source(self):
		if not frappe.get_meta(LEAD).has_field(EVENT_FIELD):
			self.skipTest("the site has no event field on a lead")
		frappe.db.set_single_value("Sales One Settings", "event_name", "Knit Show")
		for source in (EVENT_SOURCE, "Edit Test Source"):
			if not frappe.db.exists("CRM Lead Source", source):
				frappe.get_doc({"doctype": "CRM Lead Source", "source_name": source}).insert(
					ignore_permissions=True
				)
		api.update_lead(self.lead, {"source": EVENT_SOURCE})
		self.assertEqual(self.saved(EVENT_FIELD), "Knit Show")
		api.update_lead(self.lead, {"source": "Edit Test Source"})
		self.assertFalse(self.saved(EVENT_FIELD))

	def put_on_deal(self, mobile: str):
		frappe.set_user("Administrator")
		deal = make_deal(NORTH_ONE, "Lead Edit Test Mills")
		frappe.db.set_value("CRM Deal", deal, "mobile_no", mobile)
		frappe.set_user(NORTH_ONE)
