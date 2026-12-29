from contextlib import contextmanager
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from sales_one import deal_form
from sales_one.api import deal_capture as api
from sales_one.api import pipeline as pipeline_api
from sales_one.tests.test_create import ITEM, deal_items, make_item
from sales_one.tests.test_layout import make_customer, make_invoice
from sales_one.tests.utils import make_user

REP = "sales.one.quickdeal@example.com"
OUTSIDER = "sales.one.quickdeal.outsider@example.com"


def a_source() -> str:
	return frappe.db.get_value("CRM Lead Source", {}) or (
		frappe.get_doc({"doctype": "CRM Lead Source", "source_name": "Quick Deal Test"})
		.insert(ignore_permissions=True)
		.name
	)


def customer_contact(customer: str, first_name: str, mobile: str, primary: int = 0) -> str:
	contact = frappe.get_doc(
		{
			"doctype": "Contact",
			"first_name": first_name,
			"is_primary_contact": primary,
			"designation": "Purchase",
			"links": [{"link_doctype": "Customer", "link_name": customer}],
		}
	)
	contact.append("phone_nos", {"phone": mobile, "is_primary_mobile_no": 1})
	contact.insert(ignore_permissions=True)
	if primary:
		frappe.db.set_value("Customer", customer, "customer_primary_contact", contact.name)
	return contact.name


@contextmanager
def closing_date_mandatory():
	"""As on a site whose Customize Form makes the field mandatory."""
	field = frappe.get_meta("CRM Deal").get_field("expected_closure_date")
	with patch.object(field, "reqd", 1):
		yield


class TestQuickDealCapture(FrappeTestCase):
	def setUp(self):
		frappe.db.savepoint("quick_deal_test")
		make_user(REP, "Sales One User", "Sales User", "Employee")
		make_user(OUTSIDER, "Employee")
		frappe.set_user(REP)

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="quick_deal_test")

	def values(self, **extra) -> dict:
		return {
			"organization_name": "Quick Mills Test",
			"first_name": "Quinn",
			"mobile_no": "98765 41001",
			"source": a_source(),
			"next_action": "Send quotation",
			"due_date": add_days(nowdate(), 1),
			"items": deal_items(150, 210),
			**extra,
		}

	def test_options_list_sources_and_next_actions(self):
		options = api.get_deal_options()
		self.assertIn(a_source(), options["sources"])
		self.assertIn(
			{"label": "Send swatch / sample", "task": "Send swatch / sample to {0}"}, options["next_actions"]
		)

	def test_save_makes_the_deal_its_task_and_its_remarks(self):
		made = api.create_quick_deal(self.values(remarks="Wants <b>soft</b> hand\nfeel", designation="Owner"))
		deal = frappe.get_doc("CRM Deal", made["name"])
		self.assertEqual((deal.deal_owner, deal.source), (REP, a_source()))
		self.assertEqual([(row.product_code, row.qty, row.rate) for row in deal.products], [(ITEM, 150, 210)])
		# no value typed on this form: the lines' total
		self.assertEqual((made["value"], deal.expected_deal_value), (31500, 31500))
		self.assertEqual((made["qty"], made["lines"]), (150, 1))

		task = frappe.get_doc("CRM Task", {"reference_docname": deal.name})
		self.assertEqual(task.title, "Send quotation to Quick Mills Test")
		self.assertEqual((task.assigned_to, str(task.due_date.date())), (REP, add_days(nowdate(), 1)))
		note = frappe.get_doc("FCRM Note", {"reference_docname": deal.name})
		self.assertEqual(note.content, "Wants &lt;b&gt;soft&lt;/b&gt; hand<br>feel")
		# the deal page reads it back as the typed text, not as escape codes
		timeline = pipeline_api.get_record("CRM Deal", deal.name)["timeline"]
		self.assertIn("Wants <b>soft</b> hand\nfeel", [item["text"] for item in timeline])
		contact = frappe.get_doc("Contact", deal.contacts[0].contact)
		self.assertEqual((contact.first_name, contact.designation), ("Quinn", "Owner"))

	def test_save_asks_for_source_next_action_due_quantity_and_rate(self):
		cases = [
			({"source": ""}, "Pick the source"),
			({"next_action": "Dance"}, "Pick the next action"),
			({"due_date": ""}, "when the next action is due"),
			({"due_date": add_days(nowdate(), -1)}, "can't be due in the past"),
			({"items": deal_items(0, 210)}, "type the quantity"),
			({"items": [{"item_code": make_item(ITEM), "qty": 5}]}, "type the rate"),
			({"items": deal_items(5, 0)}, "rate above zero"),
			({"organization_name": ""}, "Pick the customer"),
		]
		for change, message in cases:
			with self.subTest(message), self.assertRaisesRegex(frappe.ValidationError, message):
				api.create_quick_deal(self.values(**change))
		self.assertFalse(frappe.db.exists("CRM Deal", {"deal_owner": REP}))

	def test_closing_date_is_asked_for_where_the_site_makes_it_mandatory(self):
		self.assertFalse(api.get_deal_options()["needs_closing_date"])
		closing = add_days(nowdate(), 14)
		with closing_date_mandatory():
			self.assertTrue(api.get_deal_options()["needs_closing_date"])
			for day, message in (("", "Pick the expected closing date"), (add_days(nowdate(), -1), "in the past")):
				with self.assertRaisesRegex(frappe.ValidationError, message):
					api.create_quick_deal(self.values(expected_closure_date=day))
			made = api.create_quick_deal(self.values(expected_closure_date=closing))
		self.assertEqual(str(frappe.db.get_value("CRM Deal", made["name"], "expected_closure_date")), closing)

	def test_deal_for_a_customer_keeps_the_picked_contact_as_its_main_contact(self):
		if not deal_form.can_pick_customer():
			self.skipTest("This site's deals can't keep a customer (no Pranera CRM)")
		frappe.set_user("Administrator")
		customer = make_customer("Quick Knits Customer Test")
		primary = customer_contact(customer, "Prem", "98765 41002", primary=1)
		buyer = customer_contact(customer, "Bala", "98765 41003")
		frappe.set_user(REP)

		card = api.get_deal_customer(customer)
		self.assertEqual({row.name for row in card["contacts"]}, {primary, buyer})

		made = api.create_quick_deal(
			self.values(organization_name="", first_name="", mobile_no="", customer=customer, contact=buyer)
		)
		deal = frappe.get_doc("CRM Deal", made["name"])
		self.assertEqual(deal.get(deal_form.CUSTOMER_FIELD), customer)
		main = [row.contact for row in deal.contacts if row.is_primary]
		self.assertEqual(main, [buyer])
		self.assertEqual(made["task"]["title"], "Send quotation to Quick Knits Customer Test")

		# the next deal for the customer offers it among the recent ones, and its contact first
		self.assertIn(customer, [row["name"] for row in api.get_deal_customers()["recent"]])
		self.assertEqual(api.get_deal_customer(customer)["contacts"][0].name, buyer)

	def test_customer_card_shows_only_dues_over_sixty_days(self):
		frappe.set_user("Administrator")
		customer = make_customer("Quick Overdue Test")
		make_invoice("QD-OLD-TEST", customer, 1000, 700, add_days(nowdate(), -100), add_days(nowdate(), -70))
		make_invoice("QD-NEW-TEST", customer, 500, 500, add_days(nowdate(), -40), add_days(nowdate(), -10))
		frappe.set_user(REP)
		self.assertEqual(api.get_deal_customer(customer)["long_overdue"], 700)

	def test_a_user_without_sales_one_gets_nothing(self):
		frappe.set_user(OUTSIDER)
		for call in (
			lambda: api.get_deal_customers(),
			lambda: api.get_deal_fabrics(text="cotton"),
			lambda: api.create_quick_deal(self.values()),
		):
			with self.assertRaises(frappe.PermissionError):
				call()

	def test_fabrics_without_text_or_history_are_empty(self):
		self.assertEqual(api.get_deal_fabrics(), {"fabrics": [], "bought_before": False, "more": False})
