from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, getdate, nowdate

from sales_one import customer_setup, deal_form, deal_mto, stock_requests
from sales_one.api import create as create_api
from sales_one.api import deal_capture as api
from sales_one.api import pipeline as pipeline_api
from sales_one.tests.test_deal_capture import a_source
from sales_one.tests.test_stock import HSN
from sales_one.tests.test_stock_board import BUYER, FABRIC, make_fabric, order
from sales_one.tests.utils import make_user

REP = "sales.one.dealmto@example.com"
OTHER_REP = "sales.one.dealmto.other@example.com"


class TestDealMto(FrappeTestCase):
	def setUp(self):
		meta = frappe.get_meta("Item")
		if not all(meta.has_field(f) for f in ("commercial_name", "color", "width")):
			self.skipTest("this site's Item has no commercial name, colour and width")
		if not frappe.get_meta("CRM Deal").has_field(deal_mto.DELIVERY_FIELD):
			self.skipTest("the deal's Delivery Wanted By field is not made yet (migrate)")
		frappe.db.savepoint("deal_mto_test")
		if not frappe.db.exists("GST HSN Code", HSN):
			frappe.get_doc({"doctype": "GST HSN Code", "hsn_code": HSN}).insert(ignore_permissions=True)
		make_user(REP, "Sales One User", "Sales User", "Employee")
		make_user(OTHER_REP, "Sales One User", "Sales User", "Employee")
		self.navy = make_fabric("TRUE NAVY", "68OW", 760)
		# the order makes the test customer
		self.wine = make_fabric("FRENCH WINE", "68OW")
		order(self.wine)
		frappe.set_user(REP)

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="deal_mto_test")

	def values(self, **extra) -> dict:
		return {
			"organization_name": "Deal MTO Mills Test",
			"first_name": "Mani",
			"mobile_no": "98765 42001",
			"source": a_source(),
			"next_action": "Send quotation",
			"due_date": add_days(nowdate(), 1),
			"items": [
				{"item_code": self.navy, "qty": 500, "rate": 270},
				{"item_code": self.wine, "qty": 100, "rate": 285},
			],
			**extra,
		}

	def for_customer(self, **extra) -> dict:
		if not deal_form.can_pick_customer():
			self.skipTest("This site's deals can't keep a customer (no Pranera CRM)")
		return self.values(organization_name="", customer=BUYER, **extra)

	def test_a_line_of_300_kg_and_more_makes_an_mto_request_for_the_deal(self):
		wanted = add_days(nowdate(), 10)
		made = api.create_quick_deal(self.for_customer(delivery_wanted_by=wanted))

		self.assertEqual(made["delivery_wanted_by"], wanted)
		self.assertEqual(str(frappe.db.get_value("CRM Deal", made["name"], deal_mto.DELIVERY_FIELD)), wanted)
		# the 100 kg line goes from stock: only the 500 kg line is made to order
		self.assertEqual(len(made["mto"]["requests"]), 1)
		self.assertFalse(made["mto"]["waits_for_customer"])

		frappe.set_user("Administrator")
		request = frappe.get_doc(stock_requests.MTO, made["mto"]["requests"][0].name)
		self.assertEqual(
			(request.deal, request.user, request.customer, request.fabric, request.colour, request.quantity),
			(made["name"], REP, BUYER, FABRIC, "TRUE NAVY", 500),
		)
		self.assertEqual((request.status, getdate(request.needed_by)), ("Requested", getdate(wanted)))

		# the deal page shows it, waiting for the sales head's date
		frappe.set_user(REP)
		mto = pipeline_api.get_record("CRM Deal", made["name"])["mto"]
		self.assertEqual([(row.fabric, row.delivery_date) for row in mto["requests"]], [(FABRIC, None)])

	def test_a_deal_under_300_kg_makes_no_request(self):
		made = api.create_quick_deal(
			self.for_customer(items=[{"item_code": self.navy, "qty": 299, "rate": 270}])
		)
		self.assertIsNone(made["mto"])
		self.assertFalse(frappe.db.exists(stock_requests.MTO, {"deal": made["name"]}))
		self.assertIsNone(pipeline_api.get_record("CRM Deal", made["name"])["mto"])

	def test_delivery_wanted_by_cannot_be_in_the_past(self):
		with self.assertRaisesRegex(frappe.ValidationError, "can't be in the past"):
			api.create_quick_deal(self.values(delivery_wanted_by=add_days(nowdate(), -1)))
		self.assertFalse(frappe.db.exists("CRM Deal", {"deal_owner": REP}))

	def test_a_new_customer_gets_the_request_after_the_set_up_and_only_once(self):
		made = api.create_quick_deal(self.values())
		self.assertFalse(frappe.db.exists(stock_requests.MTO, {"deal": made["name"]}))
		self.assertTrue(made["mto"]["waits_for_customer"])
		self.assertEqual(
			[(row["colour"], row["quantity"]) for row in made["mto"]["lines"]], [("TRUE NAVY", 500)]
		)

		# no customer yet: nothing to send
		with self.assertRaisesRegex(frappe.ValidationError, "Set up the customer first"):
			api.request_deal_mto(made["name"])

		self.assertEqual(len(deal_mto.raise_pending(made["name"], BUYER)["requests"]), 1)
		self.assertEqual(deal_mto.raise_pending(made["name"], BUYER)["requests"], [])
		self.assertEqual(frappe.db.count(stock_requests.MTO, {"deal": made["name"]}), 1)

		mto = pipeline_api.get_record("CRM Deal", made["name"])["mto"]
		self.assertEqual((len(mto["requests"]), mto["lines"], mto["waits_for_customer"]), (1, [], False))

	def test_linking_an_existing_customer_raises_the_waiting_requests(self):
		if not customer_setup.wizard_available():
			self.skipTest("Linking a customer needs Pranera CRM's wizard")
		made = api.create_quick_deal(self.values(delivery_wanted_by=add_days(nowdate(), 5)))
		create_api.link_deal_customer(made["name"], BUYER)
		frappe.set_user("Administrator")
		request = frappe.get_doc(stock_requests.MTO, {"deal": made["name"]})
		self.assertEqual((request.customer, request.quantity), (BUYER, 500))
		self.assertEqual(getdate(request.needed_by), getdate(add_days(nowdate(), 5)))

	def test_a_failed_mto_request_does_not_undo_the_link(self):
		if not customer_setup.wizard_available():
			self.skipTest("Linking a customer needs Pranera CRM's wizard")
		made = api.create_quick_deal(self.values())
		with patch(
			"sales_one.stock_requests._row",
			side_effect=frappe.ValidationError("not a stock line you can see"),
		):
			create_api.link_deal_customer(made["name"], BUYER)
			# the explicit retry says which line failed
			with self.assertRaisesRegex(
				frappe.ValidationError, "TRUE NAVY: the MTO request couldn.t be raised"
			):
				api.request_deal_mto(made["name"])
		self.assertFalse(frappe.db.exists(stock_requests.MTO, {"deal": made["name"]}))
		frappe.set_user("Administrator")
		self.assertTrue(customer_setup.customer_of_deal(frappe.get_doc("CRM Deal", made["name"])))

	def test_exactly_300_kg_is_made_to_order(self):
		made = api.create_quick_deal(
			self.for_customer(items=[{"item_code": self.navy, "qty": 300, "rate": 270}])
		)
		self.assertEqual(len(made["mto"]["requests"]), 1)

	def test_a_wanted_date_gone_by_before_the_set_up_is_cleared(self):
		made = api.create_quick_deal(self.values(delivery_wanted_by=nowdate()))
		frappe.db.set_value("CRM Deal", made["name"], deal_mto.DELIVERY_FIELD, add_days(nowdate(), -3))
		deal_mto.raise_pending(made["name"], BUYER)
		frappe.set_user("Administrator")
		request = frappe.get_doc(stock_requests.MTO, {"deal": made["name"]})
		self.assertIsNone(request.needed_by)
		self.assertIsNone(frappe.db.get_value("CRM Deal", made["name"], deal_mto.DELIVERY_FIELD))

	def test_only_the_deal_owner_raises_its_requests(self):
		made = api.create_quick_deal(self.values())
		frappe.set_user(OTHER_REP)
		with self.assertRaises(frappe.PermissionError):
			deal_mto.raise_pending(made["name"], BUYER)
		frappe.set_user("Administrator")
		self.assertFalse(frappe.db.exists(stock_requests.MTO, {"deal": made["name"]}))
