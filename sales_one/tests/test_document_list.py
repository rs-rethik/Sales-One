# See license.txt

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from sales_one.api import create as create_api
from sales_one.api import customers as api
from sales_one.paging import page_length
from sales_one.tests.test_create import ITEM, make_customer, make_item
from sales_one.tests.test_today import make_deal
from sales_one.tests.utils import make_user

REP = "so.list.one@example.com"
OTHER_REP = "so.list.two@example.com"
MANAGER = "so.list.manager@example.com"


class TestDocumentList(FrappeTestCase):
	def setUp(self):
		self.made = {}
		frappe.set_user("Administrator")
		for user in (REP, OTHER_REP):
			make_user(user, "Sales One User", "Sales User")
		make_user(MANAGER, "Sales One Manager", "Sales Manager", "Sales User")
		make_item(ITEM)
		for customer, user, rate in (("Qzlist Alpha", REP, 90), ("Qzlist Beta", OTHER_REP, 200)):
			make_customer(customer)
			deal = make_deal(user, customer)
			frappe.set_user(user)
			self.made[customer] = create_api.create_quotation(
				{
					"party": {"doctype": "CRM Deal", "name": deal},
					"valid_till": add_days(nowdate(), 10),
					"items": [{"item_code": ITEM, "qty": 5, "rate": rate}],
				}
			)["name"]
			frappe.set_user("Administrator")

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback()

	def names(self, **values):
		found = api.get_document_list("quotes", text="Qzlist", **values)
		self.assertEqual(found["count"], len(found["rows"]))
		return [row.customer_name for row in found["rows"]]

	def test_a_rep_sees_their_own_and_a_manager_everyones(self):
		frappe.set_user(REP)
		self.assertEqual(self.names(reach="all"), ["Qzlist Alpha"])
		frappe.set_user(MANAGER)
		self.assertEqual(self.names(sort="customer_name", descending=0), ["Qzlist Alpha", "Qzlist Beta"])
		self.assertEqual(self.names(reach="mine"), [])

	def test_it_sorts_filters_and_adds_up(self):
		frappe.set_user(MANAGER)
		self.assertEqual(self.names(sort="grand_total"), ["Qzlist Beta", "Qzlist Alpha"])
		self.assertEqual(self.names(sort="grand_total", descending=0), ["Qzlist Alpha", "Qzlist Beta"])
		self.assertEqual(self.names(view="lost"), [])
		found = api.get_document_list("quotes", text="Qzlist", view="sent")
		self.assertAlmostEqual(found["value"], sum(row.base_grand_total for row in found["rows"]))
		self.assertTrue(all(row.owner_name for row in found["rows"]))
		self.assertEqual(api.get_document_list("quotes", text="Qzlist", start=2)["rows"], [])

	def test_as_many_rows_as_asked_for(self):
		frappe.set_user(MANAGER)
		asked = {"text": "Qzlist", "sort": "grand_total", "descending": 0}
		first = api.get_document_list("quotes", limit=1, **asked)
		self.assertEqual([row.customer_name for row in first["rows"]], ["Qzlist Alpha"])
		self.assertEqual(first["count"], 2)
		self.assertEqual(len(api.get_document_list("quotes", limit=1, start=1, **asked)["rows"]), 1)
		self.assertEqual(len(api.get_document_list("quotes", limit=2, **asked)["rows"]), 2)
		page = api.search_customers("Qzlist", limit=1)
		self.assertEqual((len(page["rows"]), page["more"], page["total"]), (1, True, 2))

	def test_a_page_has_a_most(self):
		self.assertEqual([page_length(n, 50) for n in (0, None, -5, "20", 9999)], [50, 50, 50, 20, 2500])

	def test_only_its_own_views_and_columns(self):
		frappe.set_user(MANAGER)
		for values in ({"sort": "owner desc, 1"}, {"view": "open"}, {"kind": "bills"}):
			with self.assertRaises(frappe.ValidationError):
				api.get_document_list(**{"kind": "quotes", **values})
		for view in ("open", "draft", "done", "all"):
			api.get_document_list("orders", view=view, sort="per_delivered")

	def test_customers_sort(self):
		frappe.set_user(MANAGER)
		rows = api.search_customers("Qzlist", descending=1)["rows"]
		self.assertEqual([row.customer_name for row in rows], ["Qzlist Beta", "Qzlist Alpha"])
		with self.assertRaises(frappe.ValidationError):
			api.search_customers("Qzlist", sort="1")
