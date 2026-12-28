from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from sales_one import card_reader
from sales_one.api import capture as api
from sales_one.tests.test_scope import make_sales_person
from sales_one.tests.test_stock import make_stock_item
from sales_one.tests.test_today import make_deal, make_lead
from sales_one.tests.utils import make_user

REP = "sales.one.rep@example.com"
OTHER_REP = "sales.one.other@example.com"
NO_CRM = "sales.one.nocrm@example.com"
MOBILE = "+91 98430 55501"


def form(**overrides) -> dict:
	values = {
		"place_type": "Walk-in",
		"place": "HO",
		"mobile_no": MOBILE,
		"contact_name": "Karthik R",
		"company_name": "Karthik Tex Test",
		"city": "Tiruppur",
		"temperature": "Hot",
		"next_action": "Call",
		"next_action_date": str(add_days(nowdate(), 2)),
		"items": [],
	}
	values.update(overrides)
	return values


def tasks_of(doctype: str, name: str) -> list[str]:
	return frappe.get_all(
		"CRM Task", filters={"reference_doctype": doctype, "reference_docname": name}, pluck="title"
	)


class TestCapture(FrappeTestCase):
	def setUp(self):
		frappe.db.savepoint("capture_test")
		make_user(REP, "Sales One User", "Sales User")
		make_user(OTHER_REP, "Sales One User", "Sales User")
		make_user(NO_CRM, "Sales One User")
		self.item = make_stock_item("SO-TEST-CAP", "SOTEST PC MATTE NAVY")

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="capture_test")

	def save(self, client_id="cap-1", **overrides):
		frappe.set_user(REP)
		return api.save_capture(form(**overrides), client_id)

	def test_new_number_becomes_a_lead_with_products_and_tasks(self):
		# a Sales Person gets the lead they make (places.py); anyone else gives it by territory
		make_sales_person("SO Capture Rep", REP)
		result = self.save(items=[{"item_code": self.item, "colour": "Navy", "qty": 500, "want": "Price"}])

		lead = frappe.get_doc("CRM Lead", result["record"]["name"])
		self.assertEqual((lead.first_name, lead.lead_owner, lead.source), ("Karthik R", REP, "Walk In"))
		self.assertEqual([p.product_name for p in lead.products], ["SOTEST PC MATTE NAVY"])
		titles = tasks_of("CRM Lead", lead.name)
		self.assertTrue(any(t.startswith("Send quotation: SOTEST PC MATTE NAVY Navy 500") for t in titles))
		self.assertIn("Call: Karthik R", titles)
		self.assertEqual(result["matched_by"], "new")
		self.assertTrue(frappe.get_all("FCRM Note", filters={"reference_docname": lead.name}))

	def test_known_open_lead_is_updated_not_duplicated(self):
		lead = make_lead(OTHER_REP, "Karthik Test")
		frappe.db.set_value("CRM Lead", lead, "mobile_no", "9843055501")

		result = self.save(items=[{"item_code": self.item, "want": "Swatch"}])

		self.assertEqual((result["record"]["name"], result["matched_by"]), (lead, "lead"))
		self.assertEqual(frappe.db.count("CRM Lead", {"mobile_no": ["like", "%55501"]}), 1)
		self.assertTrue(any(t.startswith("Send swatches") for t in tasks_of("CRM Lead", lead)))

	def test_contact_of_a_known_organisation_gets_a_new_deal(self):
		make_deal(OTHER_REP, "Velan Fabrics Test")  # makes the CRM Organization
		frappe.get_doc(
			{
				"doctype": "Contact",
				"first_name": "Velan",
				"company_name": "Velan Fabrics Test",
				"phone_nos": [{"phone": "+91 98430 55501", "is_primary_mobile_no": 1}],
			}
		).insert(ignore_permissions=True)

		result = self.save(contact_name="", company_name="", city="")

		deal = frappe.get_doc("CRM Deal", result["record"]["name"])
		self.assertEqual(
			(deal.organization, deal.deal_owner, result["matched_by"]), ("Velan Fabrics Test", REP, "contact")
		)

	def test_a_contacts_new_deal_takes_the_closing_date_the_site_asks_for(self):
		make_deal(OTHER_REP, "Velan Fabrics Test")
		frappe.get_doc(
			{
				"doctype": "Contact",
				"first_name": "Velan",
				"company_name": "Velan Fabrics Test",
				"phone_nos": [{"phone": "+91 98430 55501", "is_primary_mobile_no": 1}],
			}
		).insert(ignore_permissions=True)
		closing = add_days(nowdate(), 14)
		with patch("sales_one.closing_date.needed", return_value=True):
			with self.assertRaisesRegex(frappe.ValidationError, "Pick the expected closing date"):
				self.save()
			result = self.save(expected_closure_date=closing)
		self.assertEqual(
			str(frappe.db.get_value("CRM Deal", result["record"]["name"], "expected_closure_date")), closing
		)

	def test_confirmed_order_on_a_deal_wins_it(self):
		deal = make_deal(REP, "Arun Garments Test")
		frappe.db.set_value("CRM Deal", deal, "mobile_no", "9843055501")
		order = {
			"item_code": self.item,
			"qty": 200,
			"want": "Confirmed Order",
			"required_date": str(add_days(nowdate(), 10)),
		}

		result = self.save(items=[order])

		self.assertTrue(result["won"])
		self.assertTrue(any(t.startswith("Book order") for t in tasks_of("CRM Deal", deal)))

	def test_bulk_enquiry_needs_a_date(self):
		with self.assertRaisesRegex(frappe.ValidationError, "date they need it by"):
			self.save(items=[{"item_code": self.item, "want": "Bulk Enquiry"}])

	def test_next_action_is_required_and_not_in_the_past(self):
		with self.assertRaisesRegex(frappe.ValidationError, "Pick the date for the next action"):
			self.save(next_action_date="")
		with self.assertRaisesRegex(frappe.ValidationError, "can't be in the past"):
			self.save(next_action_date=str(add_days(nowdate(), -1)))

	def test_walk_in_location_must_be_set_up(self):
		with self.assertRaisesRegex(frappe.ValidationError, "walk-in location"):
			self.save(place="Chennai")

	def test_a_retried_save_is_stored_once(self):
		first = self.save(client_id="cap-retry")
		second = self.save(client_id="cap-retry")
		self.assertEqual(first["capture"], second["capture"])
		self.assertEqual(frappe.db.count("CRM Lead", {"mobile_no": MOBILE}), 1)

	def test_capture_needs_the_role(self):
		frappe.set_user("Administrator")
		frappe.get_doc("User", NO_CRM).remove_roles("Sales One User")
		frappe.set_user(NO_CRM)
		with self.assertRaises(frappe.PermissionError):
			api.save_capture(form(), "cap-nocrm")

	def test_lookup_names_my_lead_and_only_says_who_has_someone_elses(self):
		theirs = make_lead(OTHER_REP, "Karthik Test")
		frappe.db.set_value("CRM Lead", theirs, "mobile_no", "98430 55501")
		mine = make_lead(REP, "Mani Test")
		frappe.db.set_value("CRM Lead", mine, "mobile_no", "98430 55502")
		frappe.set_user(REP)
		found = api.lookup("9843055502")
		self.assertEqual((found["kind"], found["name"]), ("lead", mine))
		# a lead outside my scope: that it exists and who has it, never its name, title or status
		found = api.lookup("9843055501")
		self.assertEqual((found["kind"], found["restricted"]), ("lead", True))
		self.assertTrue(found["owner_name"])
		for hidden in ("name", "title", "status", "organization"):
			self.assertNotIn(hidden, found)
		self.assertEqual(api.lookup("12345")["kind"], "new")


class TestCardReader(FrappeTestCase):
	def setUp(self):
		frappe.db.savepoint("card_test")
		make_user(REP, "Sales One User", "Sales User")
		make_user(OTHER_REP, "Sales One User", "Sales User")
		frappe.set_user(REP)
		self.photo = frappe.get_doc(
			{"doctype": "File", "file_name": "card.png", "content": b"\x89PNG fake", "is_private": 1}
		).insert()

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="card_test")

	def test_card_fields_come_from_sales_ones_own_ai(self):
		answer = {"name": "Karthik R", "company": "Karthik Tex", "mobile": "919843055501", "extra": "x"}
		with (
			patch.object(card_reader.ai, "is_set_up", return_value=True),
			patch.object(card_reader.ai, "read_image_json", return_value=answer) as read,
		):
			fields = api.read_card(self.photo.file_url)
		self.assertEqual(read.call_args.args[2], "image/png")
		self.assertEqual(
			(fields["name"], fields["company"], fields["email"]), ("Karthik R", "Karthik Tex", "")
		)
		self.assertNotIn("extra", fields)

	def test_card_reading_needs_sales_ones_ai_key(self):
		with patch.object(card_reader.ai, "is_set_up", return_value=False):
			with self.assertRaisesRegex(frappe.ValidationError, "Sales One Settings"):
				api.read_card(self.photo.file_url)

	def test_someone_elses_photo_is_refused(self):
		frappe.set_user(OTHER_REP)
		frappe.set_user(OTHER_REP)
		with self.assertRaisesRegex(frappe.ValidationError, "wasn't found among your uploads"):
			api.read_card(self.photo.file_url)
