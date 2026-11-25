import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from sales_one.api import create as create_api
from sales_one.sales_one.doctype.sales_check_in.test_sales_check_in import make_user
from sales_one.tests.test_layout import make_customer
from sales_one.tests.test_today import make_deal, start_day

REP = "sales.one.create@example.com"
LATE = "sales.one.create.late@example.com"
ITEM = "SO-CREATE-TEST-ITEM"


def make_item(code: str) -> str:
	if not frappe.db.exists("Item", code):
		frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": code,
				"item_name": code,
				"item_group": frappe.db.get_value("Item Group", {"is_group": 0}),
				"stock_uom": "Nos",
				"is_stock_item": 0,
				"is_sales_item": 1,
			}
		).insert(ignore_permissions=True)
	return code


class TestCreate(FrappeTestCase):
	def setUp(self):
		frappe.db.savepoint("create_test")
		make_user(REP, "Sales One User", "Sales User", "Employee")
		make_user(LATE, "Sales One User", "Sales User")
		start_day(REP)
		frappe.set_user(REP)

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="create_test")

	def test_lead_is_mine_and_a_known_number_makes_nothing(self):
		made = create_api.create_lead(
			{"first_name": "Ravi Test", "mobile_no": "98765 40001", "organization": "Ravi Knits Test"}
		)
		lead = frappe.get_doc("CRM Lead", made["name"])
		self.assertEqual((lead.lead_owner, lead.first_name), (REP, "Ravi Test"))

		again = create_api.create_lead({"first_name": "Someone Else", "mobile_no": "+91 9876540001"})
		self.assertEqual((again["existing"]["kind"], again["existing"]["name"]), ("lead", lead.name))
		self.assertEqual(frappe.db.count("CRM Lead", {"first_name": "Someone Else"}), 0)

	def test_mobile_lookup_fills_from_the_customer_and_its_contact(self):
		frappe.set_user("Administrator")
		customer = make_customer("Lookup Mills Test")
		address = frappe.get_doc(
			{
				"doctype": "Address",
				"address_title": customer,
				"address_line1": "12 Avinashi Road",
				"city": "Coimbatore",
				"country": "India",
				"links": [{"link_doctype": "Customer", "link_name": customer}],
			}
		).insert()
		frappe.db.set_value("Customer", customer, "customer_primary_address", address.name)
		frappe.get_doc(
			{
				"doctype": "Contact",
				"first_name": "Anand",
				"last_name": "R",
				"email_ids": [{"email_id": "anand@lookup.example", "is_primary": 1}],
				"phone_nos": [{"phone": "+91 98765 40021", "is_primary_mobile_no": 1}],
				"links": [{"link_doctype": "Customer", "link_name": customer}],
			}
		).insert()
		frappe.set_user(REP)

		found = create_api.lookup_mobile("98765-40021")
		self.assertIsNone(found["existing"])
		self.assertEqual(
			found["customers"],
			[
				{
					"customer": customer,
					"organization": customer,
					"first_name": "Anand R",
					"email": "anand@lookup.example",
					"city": "Coimbatore",
				}
			],
		)
		self.assertEqual(create_api.lookup_mobile("98765 40099"), {"existing": None, "customers": []})

	def test_lead_needs_a_mobile_and_a_name(self):
		with self.assertRaisesRegex(frappe.ValidationError, "10-digit mobile"):
			create_api.create_lead({"first_name": "Ravi Test", "mobile_no": "12345"})
		with self.assertRaisesRegex(frappe.ValidationError, "person's name"):
			create_api.create_lead({"mobile_no": "98765 40002"})

	def test_deal_with_a_new_organisation_starts_at_the_first_stage(self):
		made = create_api.create_deal(
			{
				"organization_name": "Zeta Prints Test",
				"first_name": "Zeta",
				"mobile_no": "98765 40003",
				"expected_deal_value": "250000",
				"expected_closure_date": add_days(nowdate(), 20),
			}
		)
		deal = frappe.get_doc("CRM Deal", made["name"])
		first = frappe.get_all(
			"CRM Deal Status", filters={"type": "Open"}, pluck="name", order_by="position asc", limit=1
		)
		self.assertEqual(
			(deal.organization, deal.deal_owner, deal.status), ("Zeta Prints Test", REP, first[0])
		)
		self.assertEqual(deal.expected_deal_value, 250000)
		self.assertEqual(len(deal.contacts), 1)

	def test_deal_closing_date_cannot_be_in_the_past(self):
		with self.assertRaisesRegex(frappe.ValidationError, "can't be in the past"):
			create_api.create_deal(
				{"organization_name": "Late Test", "expected_closure_date": add_days(nowdate(), -1)}
			)

	def test_quotation_is_submitted_with_my_rate(self):
		customer = make_customer("Quote Create Test")
		make_item(ITEM)
		made = create_api.create_quotation(
			{
				"party": {"doctype": "Customer", "name": customer},
				"valid_till": add_days(nowdate(), 15),
				"items": [{"item_code": ITEM, "qty": 10, "rate": 120}],
			}
		)
		quotation = frappe.get_doc("Quotation", made["name"])
		self.assertEqual((quotation.docstatus, quotation.party_name), (1, customer))
		self.assertEqual((quotation.items[0].qty, quotation.items[0].rate), (10, 120))

	def test_quotation_rejects_a_zero_quantity(self):
		customer = make_customer("Quote Create Test")
		with self.assertRaisesRegex(frappe.ValidationError, "quantity above 0"):
			create_api.create_quotation(
				{
					"party": {"doctype": "Customer", "name": customer},
					"items": [{"item_code": make_item(ITEM), "qty": 0}],
				}
			)

	def test_follow_up_is_a_task_on_the_deal_for_me(self):
		frappe.set_user("Administrator")
		deal = make_deal(REP, "Follow Up Test")
		frappe.set_user(REP)
		made = create_api.create_follow_up(
			{
				"title": "Call about the 40s price",
				"due_date": add_days(nowdate(), 1),
				"reference_doctype": "CRM Deal",
				"reference_docname": deal,
			}
		)
		task = frappe.get_doc("CRM Task", made["name"])
		self.assertEqual((task.assigned_to, task.reference_docname, task.status), (REP, deal, "Todo"))
		with self.assertRaisesRegex(frappe.ValidationError, "deal or lead"):
			create_api.create_follow_up({"title": "Loose", "due_date": add_days(nowdate(), 1)})

	def test_expense_needs_an_employee(self):
		if "hrms" not in frappe.get_installed_apps():
			self.skipTest("HRMS isn't installed")
		with self.assertRaisesRegex(frappe.ValidationError, "isn't linked to an active Employee"):
			create_api.create_expense(
				{"expense_type": frappe.db.get_value("Expense Claim Type", {}), "amount": "450"}
			)

	def test_forms_wait_for_the_check_in(self):
		frappe.set_user(LATE)
		with self.assertRaisesRegex(frappe.ValidationError, "Start your day first"):
			create_api.create_lead({"first_name": "X", "mobile_no": "98765 40009"})
