import frappe
from frappe.tests.utils import FrappeTestCase

from sales_one import record
from sales_one.api import create as create_api
from sales_one.tests.test_create import make_item
from sales_one.tests.utils import make_user

REP = "sales.one.products@example.com"
OTHER = "sales.one.products.other@example.com"
FIRST = "SO-PRODUCTS-TEST-A"
SECOND = "SO-PRODUCTS-TEST-B"


class TestRecordProducts(FrappeTestCase):
	def setUp(self):
		frappe.db.savepoint("products_test")
		make_item(FIRST)
		make_item(SECOND)
		make_user(REP, "Sales One User", "Sales User", "Employee")
		make_user(OTHER, "Sales One User", "Sales User", "Employee")
		frappe.set_user(REP)
		self.lead = create_api.create_lead(
			{
				"lead_temperature": "Warm",
				"first_name": "Products Later Test",
				"mobile_no": "98765 40071",
				"items": [{"item_code": FIRST, "qty": 2, "rate": 100}],
			}
		)["name"]

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="products_test")

	def test_the_saved_cart_comes_back_with_its_quantity_and_rate(self):
		lines = create_api.get_record_products("CRM Lead", self.lead)
		self.assertEqual(
			[(line["item_code"], line["qty"], line["rate"]) for line in lines], [(FIRST, 2, 100)]
		)

	def test_a_product_is_told_by_its_name_code_and_description(self):
		text = "<div><p>Soft &amp; light knitted fabric</p></div>"
		frappe.db.set_value("Item", FIRST, {"item_name": "Full Item Name", "description": text})
		lead = record.get("CRM Lead", self.lead)["products"][0]
		picked = create_api.get_record_products("CRM Lead", self.lead)[0]
		for row in (lead, picked):
			self.assertEqual(
				(row["item_code"], row["item_name"], row["description"]),
				(FIRST, "Full Item Name", "Soft & light knitted fabric"),
			)

	def test_an_item_on_two_lines_comes_back_as_two(self):
		rows = [{"item_code": FIRST, "qty": 2, "rate": 100}, {"item_code": FIRST, "qty": 7, "rate": 90}]
		create_api.set_record_products("CRM Lead", self.lead, rows)
		lines = create_api.get_record_products("CRM Lead", self.lead)
		self.assertEqual([(line["qty"], line["rate"]) for line in lines], [(2, 100), (7, 90)])

	def test_a_line_the_picker_cannot_show_stays(self):
		lead = frappe.get_doc("CRM Lead", self.lead)
		gone = frappe.get_doc(
			{"doctype": "CRM Product", "product_code": "SO GONE FABRIC", "product_name": "SO GONE FABRIC"}
		).insert(ignore_permissions=True)
		lead.append("products", {"product_code": gone.name, "product_name": "Gone", "qty": 3, "rate": 50})
		lead.save(ignore_permissions=True)
		shown = create_api.get_record_products("CRM Lead", self.lead)
		self.assertEqual([line["item_code"] for line in shown], [FIRST])
		create_api.set_record_products("CRM Lead", self.lead, [{"item_code": SECOND, "qty": 1, "rate": 300}])
		lead.reload()
		self.assertEqual({(row.product_name, row.qty) for row in lead.products}, {("Gone", 3), (SECOND, 1)})
		self.assertEqual(lead.total, 450)

	def test_products_added_after_the_lead_replace_its_list(self):
		create_api.set_record_products(
			"CRM Lead",
			self.lead,
			[
				{"item_code": FIRST, "qty": 5, "rate": 90},
				{"item_code": SECOND, "qty": 1, "rate": 300},
			],
		)
		lead = frappe.get_doc("CRM Lead", self.lead)
		self.assertEqual(
			[(p.product_name, p.qty, p.rate, p.amount) for p in lead.products],
			[(FIRST, 5, 90, 450), (SECOND, 1, 300, 300)],
		)
		self.assertEqual((lead.total, lead.net_total), (750, 750))

		create_api.set_record_products("CRM Lead", self.lead, [])
		lead = frappe.get_doc("CRM Lead", self.lead)
		self.assertEqual((len(lead.products), lead.total), (0, 0))

	def test_every_product_needs_a_rate_and_a_real_item(self):
		with self.assertRaisesRegex(frappe.ValidationError, "type the rate"):
			create_api.set_record_products("CRM Lead", self.lead, [{"item_code": SECOND, "qty": 1}])
		with self.assertRaisesRegex(frappe.ValidationError, "wasn't found"):
			create_api.set_record_products(
				"CRM Lead", self.lead, [{"item_code": "NO-SUCH-ITEM", "qty": 1, "rate": 10}]
			)

	def test_someone_outside_the_lead_cant_change_its_products(self):
		frappe.set_user(OTHER)
		with self.assertRaises(frappe.PermissionError):
			create_api.set_record_products(
				"CRM Lead", self.lead, [{"item_code": SECOND, "qty": 1, "rate": 10}]
			)
		with self.assertRaises(frappe.PermissionError):
			create_api.get_record_products("CRM Lead", self.lead)

	def test_only_leads_and_deals_have_products_here(self):
		with self.assertRaisesRegex(frappe.ValidationError, "only on a deal or a lead"):
			create_api.get_record_products("Customer", self.lead)

	def test_a_changed_line_keeps_what_crm_put_on_it(self):
		row = frappe.get_doc("CRM Lead", self.lead).products[0]
		frappe.db.set_value("CRM Products", row.name, "discount_percentage", 10)
		create_api.set_record_products(
			"CRM Lead",
			self.lead,
			[{"item_code": SECOND, "qty": 1, "rate": 5}, {"item_code": FIRST, "qty": 4, "rate": 100}],
		)
		lead = frappe.get_doc("CRM Lead", self.lead)
		kept = lead.products[0]
		self.assertEqual((kept.name, kept.qty, kept.amount, kept.net_amount), (row.name, 4, 400, 360))
		self.assertEqual([row.idx for row in lead.products], [1, 2])
