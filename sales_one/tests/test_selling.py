from unittest.mock import patch

import frappe
from frappe.custom.doctype.property_setter.property_setter import make_property_setter
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from sales_one import create, selling
from sales_one.api import create as create_api
from sales_one.crm_lines import ITEM_FIELD
from sales_one.tests.test_create import make_item
from sales_one.tests.test_layout import make_customer
from sales_one.tests.test_today import make_deal
from sales_one.tests.utils import make_user

REP = "sales.one.selling@example.com"
ITEM = "SO-SELLING-TEST-A"
OTHER_ITEM = "SO-SELLING-TEST-B"
ASKED = "po_no"


class TestSelling(FrappeTestCase):
	def setUp(self):
		frappe.db.savepoint("selling_test")
		make_item(ITEM)
		make_item(OTHER_ITEM)
		self.customer = make_customer("Selling Start Test")
		make_property_setter("Sales Order", ASKED, "reqd", 1, "Check", validate_fields_for_doctype=False)
		frappe.clear_cache(doctype="Sales Order")
		make_user(REP, "Sales One User", "Sales User", "Employee")
		self.deal = make_deal(REP, "Selling Start Test")
		frappe.set_user(REP)
		create_api.set_record_products("CRM Deal", self.deal, [{"item_code": ITEM, "qty": 5, "rate": 90}])

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="selling_test")
		frappe.clear_cache(doctype="Sales Order")

	def start(self, doctype="CRM Deal", name=None):
		return create_api.get_selling_start("Sales Order", doctype, name or self.deal)

	def order(self, party=None, fields=None, **values):
		start = {field["fieldname"]: field["value"] for field in self.start(**(party or {}))["fields"]}
		return create_api.create_sales_order(
			{
				"party": {
					"doctype": (party or {}).get("doctype", "CRM Deal"),
					"name": (party or {}).get("name", self.deal),
				},
				"delivery_date": add_days(nowdate(), 7),
				"items": [{"item_code": ITEM, "qty": 5, "rate": 90}],
				"fields": {**start, **(fields or {})},
				**values,
			}
		)

	def test_a_mandatory_field_is_asked_and_starts_from_the_last_order(self):
		first = {field["fieldname"]: field for field in self.start()["fields"]}
		self.assertEqual((first[ASKED]["value"], first[ASKED]["options"]), ("", None))
		with self.assertRaisesRegex(frappe.ValidationError, "Fill in"):
			self.order(fields={ASKED: " "})
		made = self.order(fields={ASKED: "PO 77"})
		self.assertEqual(frappe.db.get_value("Sales Order", made["name"], ASKED), "PO 77")
		again = {field["fieldname"]: field for field in self.start()["fields"]}
		self.assertEqual((again[ASKED]["value"], again[ASKED]["last"]), ("PO 77", made["name"]))

	def test_the_sales_person_is_asked_when_the_customers_team_cant_be_used(self):
		frappe.set_user("Administrator")
		for name, group in (("SO Selling Manager", 1), ("SO Selling Rep", 0)):
			frappe.get_doc(
				{
					"doctype": "Sales Person",
					"sales_person_name": name,
					"is_group": group,
					"parent_sales_person": frappe.db.get_value(
						"Sales Person", {"is_group": 1, "parent_sales_person": ["in", ["", None]]}
					),
				}
			).insert()
		customer = frappe.get_doc("Customer", self.customer)
		customer.append("sales_team", {"sales_person": "SO Selling Rep", "allocated_percentage": 100})
		customer.save()
		make_property_setter(
			"Sales Order", "sales_team", "reqd", 1, "Check", validate_fields_for_doctype=False
		)
		frappe.clear_cache(doctype="Sales Order")
		self.assertNotIn("sales_team", [field["fieldname"] for field in self.start()["fields"]])
		made = self.order(fields={ASKED: "PO 1"})
		team = frappe.get_doc("Sales Order", made["name"]).sales_team
		self.assertEqual([row.sales_person for row in team], ["SO Selling Rep"])

		# the manager on the customer has become a group: ERPNext refuses them on an order
		frappe.db.set_value(
			"Sales Team",
			{"parenttype": "Customer", "parent": self.customer},
			"sales_person",
			"SO Selling Manager",
		)
		field = next(f for f in self.start()["fields"] if f["fieldname"] == "sales_team")
		self.assertEqual(field["value"], "SO Selling Rep")
		self.assertNotIn("SO Selling Manager", field["options"])
		made = self.order(fields={ASKED: "PO 2"})
		team = frappe.get_doc("Sales Order", made["name"]).sales_team
		self.assertEqual(
			[(row.sales_person, row.allocated_percentage) for row in team], [("SO Selling Rep", 100)]
		)
		with self.assertRaisesRegex(frappe.ValidationError, "can't be used"):
			self.order(fields={ASKED: "PO 3", "sales_team": "SO Selling Manager"})

	def test_an_order_is_billed_from_the_chosen_address(self):
		company = create.default_company()
		names = []
		for title in ("SO Selling North", "SO Selling South"):
			address = frappe.new_doc("Address")
			address.update(
				{"address_title": title, "address_type": "Billing", "address_line1": "1 Mill Road"}
			)
			address.update(
				{"city": "Tiruppur", "state": "Tamil Nadu", "country": "India", "pincode": "641601"}
			)
			address.update({"is_your_company_address": 1})
			address.append("links", {"link_doctype": "Company", "link_name": company})
			address.insert(ignore_permissions=True)
			names.append(address.name)
		field = next(f for f in self.start()["fields"] if f["fieldname"] == "company_address")
		self.assertLessEqual(set(names), {option["value"] for option in field["options"]})
		for index, name in enumerate(names):
			made = self.order(fields={ASKED: f"PO {index}", "company_address": name})
			self.assertEqual(frappe.db.get_value("Sales Order", made["name"], "company_address"), name)
		with self.assertRaisesRegex(frappe.ValidationError, "isn't an address the company bills from"):
			self.order(fields={ASKED: "PO 9", "company_address": "Somewhere Else"})
		series = frappe.db.get_value("Sales Order", made["name"], "naming_series")
		doc = frappe.get_doc("Sales Order", made["name"])
		address = selling._asked_address(doc)
		# half of the series from each: none is the usual one
		self.assertEqual(selling._series_addresses(doc, [series], address), {})
		frappe.db.set_value("Sales Order", {"naming_series": series}, "company_address", names[0])
		self.assertEqual(selling._series_addresses(doc, [series], address), {series: names[0]})

	def test_the_tax_shown_is_the_tax_saved(self):
		company = create.default_company()
		account = frappe.db.get_value("Account", {"company": company, "account_type": "Tax", "is_group": 0})
		if not account:
			self.skipTest("This site's company has no tax account")
		abbr = frappe.db.get_value("Company", company, "abbr")
		make = create._selling_doc

		def with_tax(*args):
			# as a site's tax template adds it
			doc = make(*args)
			row = {"charge_type": "On Net Total", "account_head": account, "rate": 5}
			doc.set("taxes", [{**row, "description": f"Tax - {abbr}"}])
			doc.calculate_taxes_and_totals()
			return doc

		patcher = patch.object(create, "_selling_doc", with_tax)
		patcher.start()
		self.addCleanup(patcher.stop)
		values = {
			"party": {"doctype": "CRM Deal", "name": self.deal},
			"items": [{"item_code": ITEM, "qty": 5, "rate": 90}],
		}
		orders = frappe.db.count("Sales Order")
		shown = create_api.get_selling_totals("Sales Order", values)
		self.assertEqual(frappe.db.count("Sales Order"), orders)
		self.assertEqual(shown["net_total"], 450)
		self.assertEqual([(t["label"], t["rate"], t["amount"]) for t in shown["taxes"]], [("Tax", 5, 22.5)])
		order = frappe.get_doc("Sales Order", self.order(fields={ASKED: "PO 1"})["name"])
		self.assertEqual(
			(order.total_taxes_and_charges, order.rounded_total or order.grand_total),
			(22.5, shown["grand_total"]),
		)
		quoted = create_api.get_selling_totals("Quotation", values)
		self.assertEqual(quoted["grand_total"], shown["grand_total"])

	def test_a_field_not_asked_for_is_never_written(self):
		made = self.order(fields={ASKED: "PO 1", "customer_name": "Someone Else"})
		self.assertNotEqual(frappe.db.get_value("Sales Order", made["name"], "customer_name"), "Someone Else")

	def test_an_order_from_a_deal_is_held_to_its_items_and_quantities(self):
		if not selling._rules():
			self.skipTest("Pranera's rules for a deal's order aren't installed here")
		if not frappe.get_meta("CRM Products").has_field(ITEM_FIELD):
			self.skipTest("This site's deals have no Item Code")
		frappe.set_user("Administrator")
		name = make_deal(REP, "Selling Start Test")
		deal = frappe.get_doc("CRM Deal", name)
		# as CRM's own form makes it: the item is only in Item Code
		deal.append("products", {ITEM_FIELD: ITEM, "product_name": ITEM, "qty": 100, "rate": 80})
		deal.save()
		frappe.set_user(REP)
		party = {"doctype": "CRM Deal", "name": name}
		start = self.start(**party)
		self.assertEqual([(l["item_code"], l["qty"], l["rate"]) for l in start["lines"]], [(ITEM, 100, 80)])
		self.assertEqual(start["deal"]["lines"], [{"item_code": ITEM, "qty": 100}])

		def order(*items):
			return self.order(
				party, {ASKED: "PO 1"}, items=[{"item_code": i, "qty": q, "rate": 90} for i, q in items]
			)

		for items in ([(ITEM, 106)], [(OTHER_ITEM, 100)], [(ITEM, 100), (OTHER_ITEM, 1)]):
			with self.assertRaisesRegex(frappe.ValidationError, "same item as the Deal"):
				order(*items)
		self.assertTrue(order((ITEM, 95))["name"])

	def test_an_order_is_made_only_from_a_deal(self):
		party = {"doctype": "Customer", "name": self.customer}
		orders = frappe.db.count("Sales Order")
		for refused in (
			lambda: self.start(**party),
			lambda: create_api.get_selling_start("Sales Order"),
			lambda: create_api.create_sales_order(
				{"quotation": "Q-1", "delivery_date": add_days(nowdate(), 7), "items": []}
			),
			lambda: create_api.create_sales_order(
				{"party": party, "delivery_date": add_days(nowdate(), 7), "items": []}
			),
			lambda: create_api.get_selling_totals("Sales Order", {"party": party, "items": []}),
		):
			with self.assertRaisesRegex(frappe.ValidationError, "made from a deal"):
				refused()
		self.assertEqual(frappe.db.count("Sales Order"), orders)
		self.assertTrue(create_api.get_selling_start("Quotation", "Customer", self.customer))

	def test_the_next_step_is_the_workflows_for_the_series(self):
		def move(action, allowed, condition, own=1):
			return frappe._dict(
				state="Draft", action=action, allowed=allowed, condition=condition, allow_self_approval=own
			)

		workflow = frappe._dict(
			states=[frappe._dict(state="Draft")],
			transitions=[
				move("Approve", "Sales User", None, own=0),
				move("Send for T&A", "Sales User", "doc.naming_series == 'MTO-'"),
				move("Submit", "Sales Manager", "doc.naming_series != 'MTO-'"),
			],
		)
		doc = frappe.new_doc("Sales Order")
		with patch.object(selling, "_workflow", return_value=workflow):
			self.assertEqual(selling._step(doc, "MTO-"), "Send for T&A")
			self.assertIsNone(selling._step(doc, "SO-"))

	def test_someone_elses_customer_or_deal_gives_nothing(self):
		with self.assertRaises(frappe.ValidationError):
			create_api.get_selling_start("Sales Invoice", "Customer", self.customer)
		frappe.set_user("Administrator")
		deal = make_deal("Administrator", "Selling Hidden Test")
		frappe.set_user(REP)
		with self.assertRaises(frappe.PermissionError):
			self.start("CRM Deal", deal)
