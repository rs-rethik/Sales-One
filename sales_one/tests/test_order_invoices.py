import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import nowdate

from sales_one import documents, order_invoices
from sales_one.tests.utils import make_user

ORDER, OTHER = "QZ-ORDER", "QZ-ORDER-2"


class TestOrderInvoices(FrappeTestCase):
	def setUp(self):
		frappe.db.savepoint("order_invoices_test")
		self.addCleanup(frappe.db.rollback, save_point="order_invoices_test")
		self.addCleanup(frappe.set_user, "Administrator")
		for order in (ORDER, OTHER):
			self.row("Sales Order", order, customer_name="Qz", status="To Deliver and Bill")
			self.row(
				"Sales Order Item", f"{order}-1", order, item_code="QZ-NAVY", stock_qty=100, stock_uom="Kgs"
			)

	def row(self, doctype: str, name: str, parent: str | None = None, docstatus: int = 1, **values):
		"""A bare row: enough to be read."""
		if parent:
			values |= {
				"parent": parent,
				"parenttype": doctype.removesuffix(" Item"),
				"parentfield": "items",
				"item_name": values["item_code"],
				"idx": 1,
			}
		else:
			values |= {"transaction_date": nowdate(), "posting_date": nowdate()}
		frappe.get_doc({"doctype": doctype, "name": name, "docstatus": docstatus, **values}).db_insert()

	def invoice(self, name: str, *lines: dict, docstatus: int = 1, **values):
		self.row(
			"Sales Invoice", name, docstatus=docstatus, **{"status": "Unpaid", "update_stock": 1, **values}
		)
		for index, line in enumerate(lines):
			line = {"sales_order": ORDER, "item_code": "QZ-NAVY", "uom": "Kgs", "warehouse": "QZ-WH", **line}
			line |= {"stock_qty": line["qty"], "conversion_factor": 1}
			self.row("Sales Invoice Item", f"{name}-{index}", name, docstatus, **line)

	def test_the_order_lists_its_own_invoices(self):
		self.invoice("QZ-INV", {"qty": 60}, {"qty": 36}, {"qty": 5, "sales_order": OTHER})
		self.invoice("QZ-DRAFT", {"qty": 4}, docstatus=0)
		self.invoice("QZ-CANCELLED", {"qty": 9}, docstatus=2)
		self.invoice("QZ-ELSE", {"qty": 7, "sales_order": OTHER})
		doc = documents.document("Sales Order", ORDER)
		links = {row["name"]: row for row in doc["links"] if row["doctype"] == "Sales Invoice"}
		self.assertEqual(set(links), {"QZ-INV", "QZ-DRAFT"})
		self.assertEqual(links["QZ-INV"]["quantities"], [{"uom": "Kgs", "qty": 96}])
		# within 5%: delivered, and the draft doesn't count
		self.assertEqual((doc["progress"]["percent"], doc["progress"]["complete"]), (100, True))
		self.assertEqual(doc["progress"]["lines"][0]["delivered"], 96)

	def test_an_order_not_submitted_has_no_bar(self):
		frappe.db.set_value("Sales Order", ORDER, "docstatus", 0)
		self.assertIsNone(documents.document("Sales Order", ORDER)["progress"])

	def test_batches_and_warehouses_without_prices(self):
		self.invoice(
			"QZ-INV",
			{"qty": 60, "batch_no": "B1", "rate": 500, "amount": 30000},
			{"qty": 20, "batch_no": "B1"},
			{"qty": 16, "batch_no": "B2"},
			{"qty": 5, "sales_order": OTHER, "batch_no": "B3"},
		)
		found = order_invoices.detail(ORDER, "QZ-INV")
		self.assertEqual((len(found["items"]), found["items"][0]["qty"], found["other_lines"]), (1, 96, 1))
		self.assertEqual(
			[(p["batch_no"], p["warehouse"], p["qty"]) for p in found["items"][0]["places"]],
			[("B1", "QZ-WH", 80), ("B2", "QZ-WH", 16)],
		)
		self.assertFalse({"rate", "amount", "grand_total"} & (set(found) | set(found["items"][0])))

	def test_batches_kept_in_a_bundle(self):
		self.invoice("QZ-INV", {"qty": 50, "serial_and_batch_bundle": "QZ-BUNDLE"})
		for batch, qty in (("B1", -30), ("B2", -20)):
			frappe.get_doc(
				{
					"doctype": "Serial and Batch Entry",
					"name": f"QZ-{batch}",
					"parent": "QZ-BUNDLE",
					"parenttype": "Serial and Batch Bundle",
					"parentfield": "entries",
					"batch_no": batch,
					"qty": qty,
				}
			).db_insert()
		places = order_invoices.detail(ORDER, "QZ-INV")["items"][0]["places"]
		self.assertEqual({(p["batch_no"], p["qty"]) for p in places}, {("B1", 30), ("B2", 20)})

	def test_kinds(self):
		for values, kind in (
			({}, "delivery"),
			({"is_return": 1, "update_stock": 1}, "return"),
			({"is_return": 1, "update_stock": 0}, "price"),
			({"is_debit_note": 1}, "price"),
		):
			invoice = frappe._dict({"is_return": 0, "is_debit_note": 0, "update_stock": 1, **values})
			self.assertEqual(order_invoices.kind(invoice), kind)

	def test_an_invoice_of_another_order_is_refused(self):
		self.invoice("QZ-ELSE", {"qty": 7, "sales_order": OTHER})
		self.assertRaises(frappe.ValidationError, order_invoices.detail, ORDER, "QZ-ELSE")

	def test_who_may_not_read_invoices(self):
		self.invoice("QZ-INV", {"qty": 60})
		frappe.set_user(make_user("qz.noinvoice@example.com", "Employee"))
		self.assertEqual(order_invoices.of(ORDER), [])
		self.assertRaises(frappe.PermissionError, order_invoices.detail, ORDER, "QZ-INV")
