import frappe
from erpnext.stock.doctype.item.test_item import make_item
from erpnext.stock.doctype.stock_entry.stock_entry_utils import make_stock_entry
from frappe.tests.utils import FrappeTestCase

from sales_one.api import stock as api
from sales_one.tests.utils import make_user

REP = "sales.one.rep@example.com"
NO_STOCK = "sales.one.nocrm@example.com"
STORES = "Stores - _TC"
FINISHED = "Finished Goods - _TC"
# India Compliance wants an HSN code on every sales item; 6006 is knitted fabric.
HSN = "60063200"


def make_stock_item(code: str, name: str, **properties) -> str:
	return make_item(
		code, {"item_name": name, "is_stock_item": 1, "stock_uom": "Nos", "gst_hsn_code": HSN, **properties}
	).name


def receive(item_code: str, qty: float, warehouse: str, batch_no: str | None = None):
	make_stock_entry(item_code=item_code, qty=qty, to_warehouse=warehouse, rate=100, batch_no=batch_no)


def reserve(item_code: str, warehouse: str, qty: float):
	"""What a submitted Sales Order still holds; set straight on the Bin to keep the test small."""
	frappe.db.set_value("Bin", {"item_code": item_code, "warehouse": warehouse}, "reserved_qty", qty)


def make_batch(item_code: str, batch_id: str) -> str:
	return (
		frappe.get_doc({"doctype": "Batch", "batch_id": batch_id, "item": item_code})
		.insert(ignore_permissions=True)
		.name
	)


class TestStock(FrappeTestCase):
	def setUp(self):
		frappe.db.savepoint("stock_test")
		if not frappe.db.exists("GST HSN Code", HSN):
			frappe.get_doc({"doctype": "GST HSN Code", "hsn_code": HSN}).insert(ignore_permissions=True)
		make_user(REP, "Sales One User", "Sales User")
		make_user(NO_STOCK, "Sales One User")

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="stock_test")

	def test_search_matches_words_in_code_or_name_with_totals(self):
		navy = make_stock_item("SO-TEST-PCM-NAVY", "SOTEST MATTE COLLAR NAVY")
		make_stock_item("SO-TEST-PCM-RED", "SOTEST MATTE COLLAR RED")
		make_stock_item("SO-TEST-OLD", "SOTEST MATTE COLLAR NAVY OLD", disabled=1)
		make_stock_item("SO-TEST-SERVICE", "SOTEST MATTE NAVY SERVICE", is_stock_item=0)
		receive(navy, 120, STORES)
		receive(navy, 30, FINISHED)
		reserve(navy, STORES, 50)

		frappe.set_user(REP)
		result = api.search_items("sotest matte navy")

		self.assertEqual([r.name for r in result["rows"]], [navy])
		row = result["rows"][0]
		self.assertEqual((row.in_stock, row.reserved, row.available), (150, 50, 100))
		self.assertEqual(api.search_items("so-test-pcm")["rows"][1].name, "SO-TEST-PCM-RED")
		self.assertEqual(api.search_items("   ")["rows"], [])

	def test_item_stock_is_per_warehouse_most_available_first(self):
		item = make_stock_item("SO-TEST-DNC", "DNC WHITE 28OW")
		receive(item, 40, STORES)
		receive(item, 90, FINISHED)
		reserve(item, STORES, 60)

		frappe.set_user(REP)
		stock = api.get_item_stock(item)

		self.assertEqual(
			[(w["warehouse"], w["in_stock"], w["available"]) for w in stock["warehouses"]],
			[(FINISHED, 90, 90), (STORES, 40, 0)],
		)
		self.assertEqual((stock["in_stock"], stock["available"]), (130, 70))

	def test_batches_show_what_each_batch_holds(self):
		item = make_stock_item("SO-TEST-LOT", "FLOH NAVY 180 GSM", has_batch_no=1)
		big, small = make_batch(item, "SO-TEST-LOT-A"), make_batch(item, "SO-TEST-LOT-B")
		receive(item, 25, STORES, big)
		receive(item, 8, STORES, small)

		frappe.set_user(REP)
		batches = api.get_batches(item, STORES)

		self.assertEqual([(b["batch_no"], b["qty"]) for b in batches["rows"]], [(big, 25), (small, 8)])
		self.assertEqual(api.get_batches(item, FINISHED)["rows"], [])

	def test_batches_of_every_warehouse(self):
		item = make_stock_item("SO-TEST-LOT-ALL", "FLOH NAVY 180 GSM", has_batch_no=1)
		spread, single = make_batch(item, "SO-TEST-LOT-C"), make_batch(item, "SO-TEST-LOT-D")
		receive(item, 25, STORES, spread)
		receive(item, 10, FINISHED, spread)
		receive(item, 8, STORES, single)

		frappe.set_user(REP)
		batches = api.get_batches(item)

		self.assertEqual([(b["batch_no"], b["qty"]) for b in batches["rows"]], [(spread, 35), (single, 8)])
		self.assertEqual(
			[(w["warehouse"], w["qty"]) for w in batches["rows"][0]["warehouses"]],
			[(STORES, 25), (FINISHED, 10)],
		)
		self.assertTrue(batches["rows"][0]["warehouses"][0]["warehouse_name"])
		self.assertEqual(batches["total"], 2)

	def test_stock_list_finds_an_item_by_batch_number(self):
		item = make_stock_item("SO-TEST-LOT-FIND", "MARS CUFF Z", has_batch_no=1)
		wanted, other = make_batch(item, "26PTIN1733/WO/26/12317"), make_batch(item, "26PTIN1733/WO/26/99")
		receive(item, 5, STORES, wanted)
		receive(item, 40, STORES, other)

		frappe.set_user(REP)
		rows = api.get_stock_list("26PTIN1733/WO/26/12317")["rows"]
		self.assertEqual([(r["name"], r["batch_no"]) for r in rows], [(item, wanted)])

		# copied from a page that marks where the code may wrap: zero-width spaces after each "/"
		pasted = "26PTIN1733/\u200bWO/\u200b26/\u200b12317"
		self.assertEqual([r["name"] for r in api.get_stock_list(pasted)["rows"]], [item])

		batches = api.get_batches(item, first=wanted)["rows"]
		self.assertEqual([b["batch_no"] for b in batches], [wanted, other])

	def test_stock_list_finds_words_in_any_order_across_colour_and_width(self):
		meta = frappe.get_meta("Item")
		if not all(meta.has_field(f) for f in ("commercial_name", "color", "width")):
			self.skipTest("this site's Item has no commercial name, colour and width")
		wanted = make_stock_item(
			"SO-TEST-CUFF-G", "Knitted Cuff", commercial_name="MARS CUFF Z", color="GREIGE", width="14.5X1.5"
		)
		make_stock_item(
			"SO-TEST-CUFF-R", "Knitted Cuff", commercial_name="MARS CUFF Z", color="RED", width="14.5X1.5"
		)
		make_stock_item(
			"SO-TEST-CUFF-W", "Knitted Cuff", commercial_name="MARS CUFF Z", color="GREIGE", width="15X2"
		)

		frappe.set_user(REP)
		rows = api.get_stock_list("greige mars cuff 14.5")["rows"]
		self.assertEqual([r["name"] for r in rows], [wanted])
		self.assertEqual((rows[0]["color"], rows[0]["width"]), ("GREIGE", "14.5X1.5"))

	def test_item_code_prefix_limits_every_list(self):
		shown = make_stock_item("SKFTEST-CUFF", "Prefix Test Cuff")
		hidden = make_stock_item("GKFTEST-CUFF", "Prefix Test Cuff")
		frappe.db.set_single_value("Sales One Settings", "item_code_prefix", "SKFTEST")
		frappe.clear_document_cache("Sales One Settings", "Sales One Settings")
		self.addCleanup(frappe.clear_document_cache, "Sales One Settings", "Sales One Settings")

		frappe.set_user(REP)
		for rows in (
			api.get_stock_list("prefix test cuff")["rows"],
			api.get_stock_list()["rows"],
			api.search_items("prefix test cuff")["rows"],
		):
			names = [r["name"] for r in rows]
			self.assertIn(shown, names)
			self.assertNotIn(hidden, names)

	def test_batches_only_for_batch_items(self):
		item = make_stock_item("SO-TEST-PLAIN", "POLYBAG 12X16")
		frappe.set_user(REP)
		with self.assertRaisesRegex(frappe.ValidationError, "isn't kept in batches"):
			api.get_batches(item, STORES)

	def test_stock_needs_a_sales_role(self):
		frappe.set_user(NO_STOCK)
		with self.assertRaises(frappe.PermissionError):
			api.search_items("navy")

	def test_search_shows_the_selling_rate_to_people_who_quote(self):
		item = make_stock_item("SO-TEST-RATE", "SOTEST RATE ITEM")
		frappe.get_doc(
			{
				"doctype": "Item Price",
				"item_code": item,
				"price_list": "Standard Selling",
				"price_list_rate": 276,
			}
		).insert(ignore_permissions=True)
		frappe.set_user(REP)
		self.assertEqual(api.search_items("sotest rate")["rows"][0].rate, 276)

	def test_catalogue_lists_stock_free_to_sell_first(self):
		from sales_one import stock

		empty = make_stock_item("SO-TEST-CAT-A", "SOTESTCAT A EMPTY", is_sales_item=1)
		few = make_stock_item("SO-TEST-CAT-B", "SOTESTCAT B FEW", is_sales_item=1)
		many = make_stock_item("SO-TEST-CAT-C", "SOTESTCAT C MANY", is_sales_item=1)
		held = make_stock_item("SO-TEST-CAT-D", "SOTESTCAT D HELD", is_sales_item=1)
		receive(few, 5, STORES)
		receive(many, 50, STORES)
		receive(held, 20, STORES)
		# all of it held by orders: nothing free to sell, so it goes with the empty ones
		reserve(held, STORES, 20)
		stock.in_stock_order.clear_cache()

		frappe.set_user(REP)
		by_stock = api.get_catalogue("sotestcat")["rows"]
		by_name = api.get_catalogue("sotestcat", sort="name")["rows"]

		self.assertEqual([r.name for r in by_stock], [many, few, empty, held])
		self.assertEqual([r.name for r in by_name], [empty, few, many, held])
		with self.assertRaisesRegex(frappe.ValidationError, "by stock or by name"):
			api.get_catalogue("sotestcat", sort="price")

	def test_stock_list_shows_every_stock_item_free_to_sell_first(self):
		from sales_one import stock

		empty = make_stock_item("SO-TEST-LIST-A", "SOTESTLIST A EMPTY")
		many = make_stock_item("SO-TEST-LIST-B", "SOTESTLIST B MANY")
		# not a sales item: the Stock page still lists it, the catalogue doesn't
		few = make_stock_item("SO-TEST-LIST-C", "SOTESTLIST C FEW", is_sales_item=0)
		receive(few, 5, STORES)
		receive(many, 50, STORES)
		stock.in_stock_order.clear_cache()

		frappe.set_user(REP)
		rows = api.get_stock_list("sotestlist")["rows"]
		self.assertEqual([r.name for r in rows], [many, few, empty])
		self.assertEqual((rows[0].in_stock, rows[0].available), (50, 50))
		# no text: every stock item, so the page has a list before anything is typed
		self.assertTrue(api.get_stock_list()["rows"])

		frappe.set_user(NO_STOCK)
		with self.assertRaises(frappe.PermissionError):
			api.get_stock_list()
