"""Who a new lead goes to (sales_one/places.py), on the scope tests' hierarchy (test_scope.py)."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from sales_one import places
from sales_one.api import create as create_api
from sales_one.tests.test_scope import LOOSE, NORTH_HEAD, NORTH_ONE, make_hierarchy, make_territory

SALES_PERSON = "custom_sales_person"


class TestNewLeadOwner(FrappeTestCase):
	def setUp(self):
		frappe.db.savepoint("places_test")
		make_hierarchy()

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="places_test")

	def _lead(self, user: str, mobile: str) -> dict:
		frappe.set_user(user)
		return create_api.create_lead(
			{
				"lead_temperature": "Warm",
				"first_name": "Owner Test",
				"mobile_no": mobile,
				"state": "",
				"city": "SO North City",
			}
		)

	def test_a_sales_person_gets_the_lead_they_make(self):
		made = self._lead(NORTH_ONE, "98765 40081")
		lead = frappe.get_doc("CRM Lead", made["name"])
		# the city's region, not the city
		self.assertEqual((lead.lead_owner, lead.territory), (NORTH_ONE, "SO North"))
		if lead.meta.has_field(SALES_PERSON):
			self.assertEqual(lead.get(SALES_PERSON), "SO North One")
		self.assertTrue(made["can_open"])

	def test_someone_who_isnt_a_sales_person_gives_it_by_territory(self):
		# SO North City has no manager: the one of SO North, above it, gets the lead
		made = self._lead(LOOSE, "98765 40082")
		lead = frappe.get_doc("CRM Lead", made["name"])
		self.assertEqual(lead.lead_owner, NORTH_HEAD)
		if lead.meta.has_field(SALES_PERSON):
			self.assertEqual(lead.get(SALES_PERSON), "SO North Head")
		self.assertFalse(made["can_open"])

	def test_no_manager_up_the_tree_keeps_it_with_its_maker(self):
		self.assertEqual(places.owner_for(LOOSE, None), (LOOSE, None))

	def test_a_city_under_a_state_group_gets_the_region_above_both(self):
		# as Ernakulam → Kerala → ROI
		make_territory("SO North State", parent="SO North", group=1)
		make_territory("SO North Town", parent="SO North State")
		self.assertEqual(places.region_of("SO North Town"), "SO North")

	def test_a_region_or_the_root_stays_as_it_is(self):
		root = frappe.db.get_value("CRM Territory", {"parent_crm_territory": ["in", ["", None]]})
		self.assertEqual(
			[places.region_of(name) for name in ("SO North", root, None, "SO No Such Place")],
			["SO North", root, None, None],
		)


LISTS = {
	"states": ["Kerala", "Tamil Nadu"],
	"cities": {"Tamil Nadu": ["Coimbatore", "Erode", "Tiruppur"], "Kerala": ["Ernakulam"]},
	"home_state": "Tamil Nadu",
}


class TestGstPlace(FrappeTestCase):
	"""The state and city a GSTIN's address gives the lead form. The lists are fixed here, so the test
	doesn't depend on the site's CRM Territory, and India Post is never called."""

	def test_the_portals_district_is_used_when_the_list_has_it(self):
		with (
			patch.object(places, "options", return_value=LISTS),
			patch.object(places, "_pincode_cities", side_effect=AssertionError("India Post called")),
		):
			self.assertEqual(
				places.of_gst_address({"state": "TAMIL NADU", "city": "Tirupur", "pincode": "641604"}),
				{"state": "Tamil Nadu", "city": "Tiruppur"},
			)

	def test_else_the_pincode_names_the_city(self):
		# a district the list doesn't have: India Post's names for the pincode, the first one listed
		with (
			patch.object(places, "options", return_value=LISTS),
			patch.object(places, "_pincode_cities", return_value=["Avinashi", "Tiruppur"]),
		):
			self.assertEqual(
				places.of_gst_address({"state": "Tamil Nadu", "city": "Avanashi Taluk", "pincode": "641654"}),
				{"state": "Tamil Nadu", "city": "Tiruppur"},
			)

	def test_a_city_nobody_lists_is_kept_as_written(self):
		with (
			patch.object(places, "options", return_value=LISTS),
			patch.object(places, "_pincode_cities", return_value=[]),
		):
			self.assertEqual(
				places.of_gst_address({"state": "Kerala", "city": "MUNNAR", "pincode": ""}),
				{"state": "Kerala", "city": "Munnar"},
			)
