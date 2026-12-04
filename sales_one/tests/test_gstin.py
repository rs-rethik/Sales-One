import frappe
from frappe.tests.utils import FrappeTestCase

from sales_one.api import create as create_api
from sales_one.sales_one.doctype.sales_check_in.test_sales_check_in import make_user
from sales_one.tests.test_layout import make_customer
from sales_one.tests.test_today import start_day

REP = "sales.one.gstin@example.com"
KNOWN = "33AAACG1234K1Z5"
NEW = "33AAACV5678M1Z2"
# Pranera CRM keeps each portal answer in the cache by GSTIN (erpnext_customer.lookup_gstin): a
# cached answer stands in for the GST portal, which a test must not call
PORTAL_CACHE = "pranera_crm_gstin_lookup_"


class TestLeadGstin(FrappeTestCase):
	def setUp(self):
		if "pranera_crm" not in frappe.get_installed_apps():
			self.skipTest("the GSTIN lookup is Pranera CRM's")
		frappe.db.savepoint("gstin_test")
		make_user(REP, "Sales One User", "Sales User")
		start_day(REP)
		frappe.cache.set_value(
			PORTAL_CACHE + NEW,
			{
				# a proprietorship: the portal's business name is the trade name
				"business_name": "Velan Tex",
				"legal_name": "Velan Fabrics Private Limited",
				"gst_category": "Registered Regular",
				"status": "Active",
				"address": {"city": "Tiruppur", "pincode": "641601", "state": "Tamil Nadu"},
			},
			expires_in_sec=300,
		)

	def tearDown(self):
		frappe.cache.delete_value(PORTAL_CACHE + NEW)
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="gstin_test")

	def test_a_new_gstin_gives_the_legal_name_and_makes_nothing(self):
		before = (frappe.db.count("Customer"), frappe.db.count("Address"), frappe.db.count("Contact"))
		frappe.set_user(REP)
		found = create_api.organization_for_gstin(NEW.lower())
		self.assertEqual(
			(found["gstin"], found["organization"], found["customer"]),
			(NEW, "VELAN FABRICS PRIVATE LIMITED", None),
		)
		self.assertEqual(
			(frappe.db.count("Customer"), frappe.db.count("Address"), frappe.db.count("Contact")), before
		)

	def test_a_customers_gstin_gives_the_customers_name(self):
		customer = make_customer("Sri Murugan Gstin Test")
		frappe.db.set_value("Customer", customer, "gstin", KNOWN)
		frappe.set_user(REP)
		found = create_api.organization_for_gstin(KNOWN)
		self.assertEqual((found["organization"], found["customer"]), ("Sri Murugan Gstin Test", customer))
		# all from the customer: a place and a contact key, even when the customer has neither
		self.assertTrue({"state", "city", "contact"} <= set(found))

	def test_the_lead_keeps_the_gstin_in_capitals(self):
		frappe.set_user(REP)
		made = create_api.create_lead(
			{
				"lead_temperature": "Warm",
				"first_name": "Gstin Test",
				"mobile_no": "98765 40071",
				"organization": "Velan Fabrics Private Limited",
				"gstin": " 33aaacv5678m1z2 ",
			}
		)
		self.assertEqual(
			frappe.db.get_value("CRM Lead", made["name"], ["custom_gstin", "organization"]),
			(NEW, "VELAN FABRICS PRIVATE LIMITED"),
		)

	def test_a_wrong_gstin_stops_the_lead_and_none_is_fine(self):
		frappe.set_user(REP)
		with self.assertRaisesRegex(frappe.ValidationError, "isn't valid"):
			create_api.create_lead(
				{
					"lead_temperature": "Warm",
					"first_name": "Gstin Test",
					"mobile_no": "98765 40072",
					"gstin": "33ABC",
				}
			)
		made = create_api.create_lead(
			{"lead_temperature": "Warm", "first_name": "No Gstin Test", "mobile_no": "98765 40073"}
		)
		self.assertFalse(frappe.db.get_value("CRM Lead", made["name"], "custom_gstin"))


class TestOwnLookupSite(FrappeTestCase):
	"""Sales One's own GST lookup site (sales_one_gstin_lookup_site) applies only inside its lookups."""

	def tearDown(self):
		frappe.local.conf.pop("sales_one_gstin_lookup_site", None)

	def test_it_is_used_inside_and_put_back_after(self):
		from sales_one.gstin import _own_lookup_site

		before = frappe.local.conf.get("gstin_lookup_site")
		own = {"url": "https://lookup.example", "api_key": "k", "api_secret": "s"}
		frappe.local.conf["sales_one_gstin_lookup_site"] = own
		with _own_lookup_site():
			self.assertEqual(frappe.conf.get("gstin_lookup_site"), own)
		self.assertEqual(frappe.local.conf.get("gstin_lookup_site"), before)

	def test_without_it_the_sites_own_setting_stays(self):
		from sales_one.gstin import _own_lookup_site

		before = frappe.local.conf.get("gstin_lookup_site")
		with _own_lookup_site():
			self.assertEqual(frappe.conf.get("gstin_lookup_site"), before)
