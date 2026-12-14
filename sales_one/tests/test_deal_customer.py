import frappe
from frappe.tests.utils import FrappeTestCase

from sales_one import deal_customer
from sales_one.tests.test_layout import make_customer
from sales_one.tests.test_today import make_deal
from sales_one.tests.utils import make_user

REP = "sales.one.dealcustomer@example.com"
CUSTOMER = "Deal Customer Test Mills"


def make_contact(first_name: str, email: str, customer: str | None = None) -> str:
	links = [{"link_doctype": "Customer", "link_name": customer}] if customer else []
	return (
		frappe.get_doc(
			{
				"doctype": "Contact",
				"first_name": first_name,
				"last_name": "Test",
				"email_ids": [{"email_id": email, "is_primary": 1}],
				"links": links,
			}
		)
		.insert(ignore_permissions=True)
		.name
	)


class TestDealCustomer(FrappeTestCase):
	def setUp(self):
		frappe.db.savepoint("deal_customer_test")
		make_user(REP, "Sales One User", "Sales User")
		make_customer(CUSTOMER)
		self.deal = make_deal(REP, "Deal Customer Test Org")
		self.lead_contact = make_contact("Leadperson", "leadperson@example.com")
		deal = frappe.get_doc("CRM Deal", self.deal)
		deal.append("contacts", {"contact": self.lead_contact, "is_primary": 1})
		deal.save(ignore_permissions=True)

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="deal_customer_test")

	def test_customers_primary_contact_becomes_the_deals_main_contact(self):
		make_contact("Oldest", "oldest@example.com", CUSTOMER)
		accounts = make_contact("Accounts", "accounts@example.com", CUSTOMER)
		frappe.db.set_value("Customer", CUSTOMER, "customer_primary_contact", accounts)
		frappe.set_user(REP)
		deal_customer.fill(self.deal, CUSTOMER)

		deal = frappe.get_doc("CRM Deal", self.deal)
		self.assertEqual([row.contact for row in deal.contacts if row.is_primary], [accounts])
		# the lead's person stays on the deal
		self.assertIn(self.lead_contact, [row.contact for row in deal.contacts])
		self.assertEqual((deal.email, deal.first_name), ("accounts@example.com", "Accounts"))
		if deal.meta.has_field("custom_customer"):
			self.assertEqual(deal.custom_customer, CUSTOMER)

	def test_oldest_contact_when_no_primary_is_set(self):
		oldest = make_contact("Oldest", "oldest@example.com", CUSTOMER)
		make_contact("Newer", "newer@example.com", CUSTOMER)
		frappe.db.set_value("Customer", CUSTOMER, "customer_primary_contact", None)
		self.assertEqual(deal_customer.details(CUSTOMER).contact.name, oldest)

	def test_territory_and_industry_only_when_crm_has_them(self):
		territory = frappe.db.get_value("Customer", CUSTOMER, "territory")
		if not frappe.db.exists("CRM Territory", territory):
			frappe.get_doc({"doctype": "CRM Territory", "territory_name": territory}).insert(
				ignore_permissions=True
			)
		industry = "Deal Customer Test Industry"
		frappe.get_doc({"doctype": "Industry Type", "industry": industry}).insert(ignore_permissions=True)
		frappe.db.set_value("Customer", CUSTOMER, "industry", industry)
		# no CRM Industry of that name: the deal keeps its own
		self.assertEqual(
			(deal_customer.details(CUSTOMER).territory, deal_customer.details(CUSTOMER).industry),
			(territory, None),
		)

		frappe.get_doc({"doctype": "CRM Industry", "industry": industry}).insert(ignore_permissions=True)
		frappe.set_user(REP)
		deal_customer.fill(self.deal, CUSTOMER)
		deal = frappe.db.get_value("CRM Deal", self.deal, ["territory", "industry"], as_dict=True)
		self.assertEqual((deal.territory, deal.industry), (territory, industry))

	def test_someone_elses_deal_is_refused(self):
		other = make_user("sales.one.dealcustomer.other@example.com", "Sales One User", "Sales User")
		frappe.set_user(other)
		with self.assertRaises(frappe.PermissionError):
			deal_customer.fill(self.deal, CUSTOMER)
