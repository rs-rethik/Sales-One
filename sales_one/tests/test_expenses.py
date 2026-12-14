import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from sales_one.api import create as create_api
from sales_one.api import me as me_api
from sales_one.tests.utils import make_user

REP = "sales.one.claims@example.com"
APPROVER = "sales.one.approver@example.com"
OTHER = "sales.one.claims.other@example.com"
TRAVEL = "SO Test Travel"
NO_ACCOUNT = "SO Test No Account"
FOOD = "SO Test Food"


def make_employee(user: str, approver: str | None = None) -> str:
	company = frappe.db.get_value("Company", {})
	name = frappe.db.get_value("Employee", {"user_id": user})
	if name:
		frappe.db.set_value("Employee", name, "expense_approver", approver)
		return name
	return (
		frappe.get_doc(
			{
				"doctype": "Employee",
				"first_name": user.split("@")[0],
				"company": company,
				"user_id": user,
				"date_of_birth": "1990-05-08",
				"date_of_joining": "2020-01-01",
				"gender": frappe.db.get_value("Gender", {}),
				"status": "Active",
				"expense_approver": approver,
			}
		)
		.insert(ignore_permissions=True)
		.name
	)


def make_expense_type(name: str, with_account: bool = True) -> str:
	if frappe.db.exists("Expense Claim Type", name):
		return name
	company = frappe.db.get_value("Company", {})
	account = frappe.db.get_value(
		"Account", {"company": company, "root_type": "Expense", "is_group": 0}, "name"
	)
	accounts = [{"company": company, "default_account": account}] if with_account else []
	frappe.get_doc({"doctype": "Expense Claim Type", "expense_type": name, "accounts": accounts}).insert(
		ignore_permissions=True
	)
	return name


class TestExpenses(FrappeTestCase):
	def setUp(self):
		if "hrms" not in frappe.get_installed_apps():
			self.skipTest("HRMS isn't installed")
		frappe.db.savepoint("expenses_test")
		make_user(REP, "Sales One User", "Employee")
		make_user(APPROVER, "Expense Approver")
		make_expense_type(TRAVEL)
		make_expense_type(FOOD)
		make_employee(REP, APPROVER)
		frappe.set_user(REP)

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="expenses_test")

	def bill(self, expense_type=TRAVEL, amount="450", **values):
		return {"expense_type": expense_type, "amount": amount, "expense_date": nowdate(), **values}

	def test_one_claim_keeps_every_bill_for_my_approver(self):
		made = create_api.create_expense(
			{"bills": [self.bill(description="Bus to <b>Tiruppur</b>"), self.bill(FOOD, "120.50")]}
		)
		self.assertTrue(made["has_approver"])
		claim = frappe.get_doc("Expense Claim", made["name"])
		self.assertEqual((claim.docstatus, claim.expense_approver), (0, APPROVER))
		self.assertEqual(
			[(row.expense_type, row.amount) for row in claim.expenses], [(TRAVEL, 450), (FOOD, 120.5)]
		)
		self.assertEqual(claim.total_claimed_amount, 570.5)
		# typed text stays text in HR's rich-text note
		self.assertNotIn("<b>", claim.expenses[0].description)

	def test_every_bill_is_checked(self):
		with self.assertRaisesRegex(frappe.ValidationError, "at least one bill"):
			create_api.create_expense({"bills": []})
		with self.assertRaisesRegex(frappe.ValidationError, "Bill 2: type the amount"):
			create_api.create_expense({"bills": [self.bill(), self.bill(amount="0")]})
		with self.assertRaisesRegex(frappe.ValidationError, "Bill 1: pick the type"):
			create_api.create_expense({"bills": [self.bill("No Such Type")]})
		with self.assertRaisesRegex(frappe.ValidationError, "can't be in the future"):
			create_api.create_expense({"bills": [self.bill(expense_date=add_days(nowdate(), 1))]})

	def test_only_types_with_an_account_for_my_company_are_offered(self):
		frappe.set_user("Administrator")
		make_expense_type(NO_ACCOUNT, with_account=False)
		frappe.set_user(REP)
		types = create_api.get_options()["expense_types"]
		self.assertIn(TRAVEL, types)
		self.assertNotIn(NO_ACCOUNT, types)
		with self.assertRaisesRegex(frappe.ValidationError, "account for your company"):
			create_api.create_expense({"bills": [self.bill(NO_ACCOUNT)]})

	def test_the_form_says_when_hr_set_no_approver(self):
		self.assertEqual(create_api.get_options()["expense_approver"], frappe.utils.get_fullname(APPROVER))
		frappe.set_user("Administrator")
		make_employee(REP, None)
		frappe.set_user(REP)
		self.assertIsNone(create_api.get_options()["expense_approver"])
		# a draft still saves: HR sets the approver later
		made = create_api.create_expense({"bills": [self.bill()]})
		self.assertFalse(made["has_approver"])

	def test_my_claims_lists_only_mine_with_their_bills(self):
		mine = create_api.create_expense({"bills": [self.bill(), self.bill(FOOD, "80")]})["name"]
		frappe.set_user("Administrator")
		make_user(OTHER, "Sales One User", "Employee")
		make_employee(OTHER, APPROVER)
		frappe.set_user(OTHER)
		theirs = create_api.create_expense({"bills": [self.bill()]})["name"]
		frappe.set_user(REP)

		listed = me_api.get_claims()
		self.assertEqual([row.name for row in listed["rows"]], [mine])
		self.assertFalse(listed["more"])
		claim = me_api.get_claim(mine)
		self.assertEqual([bill["expense_type"] for bill in claim["bills"]], [TRAVEL, FOOD])
		self.assertEqual(claim["expense_approver"], frappe.utils.get_fullname(APPROVER))
		with self.assertRaises(frappe.PermissionError):
			me_api.get_claim(theirs)
