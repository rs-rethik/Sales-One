from types import SimpleNamespace
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, getdate, nowdate

from sales_one import documents, order_edit, selling
from sales_one.api import create as create_api
from sales_one.tests.test_create import make_item
from sales_one.tests.test_layout import make_customer
from sales_one.tests.test_today import make_deal
from sales_one.tests.utils import make_user

REP = "sales.one.order.edit@example.com"
READER = "sales.one.order.reader@example.com"
ITEM, OTHER = "SO-EDIT-TEST-A", "SO-EDIT-TEST-B"


def workflow(role):
	"""A workflow whose Draft state only the role edits."""
	states = [SimpleNamespace(state="Draft", allow_edit=role, doc_status="0")]
	return SimpleNamespace(states=states, workflow_state_field="workflow_state", transitions=[])


class TestOrderEdit(FrappeTestCase):
	def setUp(self):
		frappe.db.savepoint("order_edit_test")
		make_item(ITEM)
		make_item(OTHER)
		make_customer("Order Edit Test")
		make_user(REP, "Sales One User", "Sales User", "Employee")
		deal = make_deal(REP, "Order Edit Test")
		frappe.set_user(REP)
		create_api.set_record_products("CRM Deal", deal, [{"item_code": ITEM, "qty": 5, "rate": 90}])
		self.name = create_api.create_sales_order(
			{
				"party": {"doctype": "CRM Deal", "name": deal},
				"delivery_date": add_days(nowdate(), 7),
				"items": [{"item_code": ITEM, "qty": 5, "rate": 90}],
				"fields": {},
			}
		)["name"]
		# an order that names no deal, whatever this site links
		field = documents.deal_field("Sales Order")
		if field:
			frappe.db.set_value("Sales Order", self.name, field, None, update_modified=False)

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="order_edit_test")

	def lines(self, **change):
		return [
			{key: line[key] for key in ("row", "item_code", "qty", "rate")} | change
			for line in create_api.get_order_edit(self.name)["lines"]
		]

	def save(self, **values):
		return create_api.update_sales_order(self.name, values)

	def doc(self):
		return frappe.get_doc("Sales Order", self.name)

	def test_quantity_rate_date_and_terms(self):
		day = getdate(add_days(nowdate(), 12))
		items = self.lines(qty=8, rate=95.5)
		shown = create_api.get_order_edit_totals(self.name, {"items": items})
		self.assertEqual((shown["net_total"], self.doc().net_total), (764, 450))
		self.save(items=items, delivery_date=str(day), fields={"po_no": "PO 9"})
		doc = self.doc()
		self.assertEqual((doc.items[0].qty, doc.items[0].rate, doc.net_total), (8, 95.5, 764))
		self.assertEqual((doc.delivery_date, doc.items[0].delivery_date, doc.po_no), (day, day, "PO 9"))

	def test_a_rate_typed_wins_over_the_margin_it_had(self):
		doc = self.doc()
		frappe.db.set_value(
			"Sales Order Item",
			doc.items[0].name,
			{"price_list_rate": 50, "margin_type": "Amount", "margin_rate_or_amount": 40},
		)
		for rate in (70, 45):
			self.save(items=self.lines(rate=rate))
			self.assertEqual(self.doc().items[0].rate, rate)

	def test_items_added_and_removed(self):
		self.save(items=[*self.lines(), {"item_code": OTHER, "qty": 2, "rate": 10}])
		self.assertEqual(
			[(r.item_code, r.qty, r.rate) for r in self.doc().items], [(ITEM, 5, 90), (OTHER, 2, 10)]
		)
		self.save(items=self.lines()[1:])
		self.assertEqual([r.item_code for r in self.doc().items], [OTHER])
		self.assertRaises(frappe.ValidationError, self.save, items=[])

	def test_an_order_from_a_deal_keeps_its_items(self):
		with (
			patch.object(order_edit, "_deal_of", return_value=frappe._dict(name="DEAL", products=[])),
			patch.object(selling, "_rules", return_value=True),
			patch.object(selling, "check_deal") as check,
		):
			with self.assertRaisesRegex(frappe.ValidationError, "keeps the deal's items"):
				self.save(items=[{"item_code": OTHER, "qty": 2, "rate": 10}])
			# only the terms: nothing to hold to the deal
			self.save(fields={"po_no": "PO 1"})
			check.assert_not_called()

	def test_without_write_permission(self):
		frappe.set_user("Administrator")
		make_user(READER, "Sales One User", "Sales User")
		with patch.object(
			frappe.model.document.Document,
			"has_permission",
			side_effect=lambda right="read", **_k: right != "write",
		):
			self.assertIn("permission", order_edit.locked(self.doc()))
		frappe.set_user("Guest")
		self.assertRaises(frappe.PermissionError, create_api.update_sales_order, self.name, {})

	def test_the_workflow_names_who_edits_a_state(self):
		with patch.object(selling, "_workflow", return_value=workflow("Planning Head")):
			self.assertIn("Planning Head", create_api.get_document("Sales Order", self.name)["locked"])
			self.assertRaises(frappe.PermissionError, create_api.get_order_edit, self.name)
			self.assertRaises(frappe.PermissionError, self.save, fields={"po_no": "X"})
		with patch.object(selling, "_workflow", return_value=workflow("Sales User")):
			self.assertEqual(create_api.get_document("Sales Order", self.name)["locked"], "")

	def test_a_submitted_order_stays(self):
		frappe.db.set_value("Sales Order", self.name, "docstatus", 1)
		self.assertIn("submitted", create_api.get_document("Sales Order", self.name)["locked"])
		self.assertRaises(frappe.PermissionError, self.save, fields={"po_no": "X"})

	def test_someone_elses_change_is_not_lost(self):
		opened = create_api.get_order_edit(self.name)["modified"]
		self.save(fields={"po_no": "PO 1"}, modified=opened)
		with self.assertRaisesRegex(frappe.ValidationError, "Someone changed"):
			self.save(fields={"po_no": "PO 2"}, modified=opened)

	def test_a_sales_person_who_cant_be_used_is_asked_again(self):
		with (
			patch.object(selling, "_usable", side_effect=lambda people: people - {"SO Edit Gone"}),
			patch.object(selling, "sales_people", return_value=["SO Edit Rep"]),
		):
			doc = self.doc()
			self.assertNotIn("sales_team", [f["fieldname"] for f in order_edit._fields(doc)])
			doc.set("sales_team", [{"sales_person": "SO Edit Gone", "allocated_percentage": 100}])
			asked = order_edit._fields(doc)[0]
			self.assertEqual(
				(asked["fieldname"], asked["value"], asked["required"]), ("sales_team", "", True)
			)
			self.assertRaises(
				frappe.ValidationError, order_edit._change_fields, doc, {"sales_team": "SO Edit Gone"}
			)
			order_edit._change_fields(doc, {"sales_team": "SO Edit Rep"})
			self.assertEqual(
				[(r.sales_person, r.allocated_percentage) for r in doc.sales_team], [("SO Edit Rep", 100)]
			)

	def test_only_the_forms_fields(self):
		for field in ("customer", "grand_total", "naming_series", "workflow_state"):
			self.assertRaises(frappe.ValidationError, self.save, fields={field: "X"})
		self.assertRaises(frappe.ValidationError, self.save, delivery_date=add_days(nowdate(), -3))
