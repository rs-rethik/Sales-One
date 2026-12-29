from unittest.mock import patch

import frappe
from erpnext.selling.doctype.sales_order.test_sales_order import make_sales_order
from frappe.tests.utils import FrappeTestCase

from sales_one import stock_board
from sales_one.api import deal_capture as deal_api
from sales_one.api import stock as api
from sales_one.tests.test_stock import (
	HSN,
	NO_STOCK,
	REP,
	STORES,
	make_batch,
	make_stock_item,
	receive,
	reserve,
)
from sales_one.tests.utils import make_user

FABRIC = "SOTEST MARS 200"
BUYER = "SO Test Stock Buyer"


def make_fabric(colour: str, dia: str, qty: float = 0, fabric: str = FABRIC, uom: str = "Kg") -> str:
	code = f"SOTB/{fabric}/{colour}/{dia}".replace(" ", "-")
	make_stock_item(code, "Knitted Fabric", commercial_name=fabric, color=colour, width=dia, stock_uom=uom)
	if qty:
		receive(code, qty, STORES)
	return code


def order(item_code: str, times: int = 1):
	if not frappe.db.exists("Customer", BUYER):
		frappe.get_doc(
			{
				"doctype": "Customer",
				"customer_name": BUYER,
				"customer_group": frappe.db.get_value("Customer Group", {"is_group": 0}),
				"territory": frappe.db.get_value("Territory", {"is_group": 0}),
			}
		).insert(ignore_permissions=True)
	for _ in range(times):
		make_sales_order(item_code=item_code, qty=1, rate=100, warehouse=STORES, customer=BUYER)


class TestStockBoard(FrappeTestCase):
	def setUp(self):
		meta = frappe.get_meta("Item")
		if not all(meta.has_field(f) for f in ("commercial_name", "color", "width")):
			self.skipTest("this site's Item has no commercial name, colour and width")
		frappe.db.savepoint("stock_board_test")
		if not frappe.db.exists("GST HSN Code", HSN):
			frappe.get_doc({"doctype": "GST HSN Code", "hsn_code": HSN}).insert(ignore_permissions=True)
		make_user(REP, "Sales One User", "Sales User")
		make_user(NO_STOCK, "Sales One User")

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="stock_board_test")

	def card(self, text: str, fabric: str = FABRIC) -> dict:
		cards = api.get_stock_board(text)["fabrics"]
		return next(card for card in cards if card["fabric"] == fabric)

	def test_a_fabric_card_adds_up_each_colour_over_its_dias(self):
		narrow = make_fabric("TRUE NAVY", "68OW", 760)
		make_fabric("TRUE NAVY", "72OW", 550)
		make_fabric("FRENCH WINE", "68OW")
		make_fabric("CHARCOAL", "68OW", 96)
		make_fabric("WHITE", "30X3", 400, fabric="SOTEST MARS COLLAR", uom="Nos")
		# an order holds 60 kg of the narrow navy: it is in stock, not available
		reserve(narrow, STORES, 60)

		frappe.set_user(REP)
		card = self.card("sotest mars 200")
		self.assertEqual((card["uom"], card["colours"]), ("Kg", 3))
		rows = {row["colour"]: row for row in card["rows"]}
		navy = rows["TRUE NAVY"]
		self.assertEqual((navy["in_stock"], navy["available"], navy["items"]), (1310, 1250, 2))
		self.assertEqual((navy["status"], navy["item"]), ("Available", None))
		# its dias, the one with the most to sell first (700 of the narrow are free, 550 of the wide)
		self.assertEqual((navy["dias"], navy["more_dias"]), (["68OW", "72OW"], 0))
		self.assertEqual((rows["CHARCOAL"]["status"], rows["FRENCH WINE"]["status"]), ("Low", "Out"))
		# one item behind the row: the page opens it straight away
		self.assertTrue(rows["CHARCOAL"]["item"])
		# pieces have their own Low limit, and a fabric in another unit its own card
		collar = self.card("sotest mars", "SOTEST MARS COLLAR")
		self.assertEqual((collar["uom"], collar["rows"][0]["status"]), ("Nos", "Low"))

	def test_low_follows_the_limits_in_settings(self):
		make_fabric("WHITE", "68OW", 400)
		frappe.db.set_single_value("Sales One Settings", "low_stock_kgs", 500)

		frappe.set_user(REP)
		self.assertEqual(self.card("sotest mars 200")["rows"][0]["status"], "Low")

	def test_the_most_ordered_colour_and_fabric_come_first(self):
		make_fabric("WHITE", "68OW", 900)
		black = make_fabric("BLACK", "68OW", 100)
		other = make_fabric("WHITE", "68OW", 50, fabric="SOTEST MARS 200 WOC")
		order(black, 2)
		order(other, 3)

		frappe.set_user(REP)
		cards = api.get_stock_board("sotest mars 200")["fabrics"]
		self.assertEqual([card["fabric"] for card in cards], ["SOTEST MARS 200 WOC", FABRIC])
		self.assertEqual([row["colour"] for row in cards[1]["rows"]], ["BLACK", "WHITE"])

		with patch.object(stock_board, "CHIPS", 1000):
			stock_board._top_sellers.clear_cache()
			self.addCleanup(stock_board._top_sellers.clear_cache)
			chips = api.get_stock_chips()
		self.assertIn(FABRIC, chips["fabrics"])
		self.assertIn("BLACK", [colour["name"] for colour in chips["colours"]])
		self.assertIn("68OW", chips["dias"])

	def test_a_colour_takes_the_code_of_the_listed_name_inside_it(self):
		settings = frappe.get_single("Sales One Settings")
		settings.set(
			"colours",
			[{"colour": "True Navy", "colour_code": "#22306B"}, {"colour": "NAVY", "colour_code": "#1E2A5A"}],
		)
		settings.save(ignore_permissions=True)
		make_fabric("D_TRUE NAVY", "68OW", 10)
		make_fabric("KG NAVY", "68OW", 10)
		make_fabric("PEACH FUZZ", "68OW", 10)

		frappe.set_user(REP)
		rows = {row["colour"]: row["hex"] for row in self.card("sotest mars 200")["rows"]}
		self.assertEqual(rows, {"D_TRUE NAVY": "#22306B", "KG NAVY": "#1E2A5A", "PEACH FUZZ": None})

	def test_search_finds_words_in_any_order_and_a_batch_number(self):
		wanted = make_fabric("GREIGE", "14.5X1.5", 5)
		make_fabric("RED", "14.5X1.5", 5)
		make_fabric("GREIGE", "15X2", 5)
		lot = make_stock_item("SOTB-LOT", "Knitted Cuff", commercial_name="SOTEST CUFF", has_batch_no=1)
		batch = make_batch(lot, "26PTIN1733/WO/26/12317")
		receive(lot, 5, STORES, batch)

		frappe.set_user(REP)
		rows = self.card("greige sotest mars 14.5")["rows"]
		self.assertEqual([(row["colour"], row["item"]) for row in rows], [("GREIGE", wanted)])
		# pasted from a page that marks where the code may wrap: zero-width spaces after each "/"
		row = self.card("26PTIN1733/​WO/​26/​12317", "SOTEST CUFF")["rows"][0]
		self.assertEqual((row["batch_no"], row["batch_item"]), (batch, lot))
		self.assertEqual(api.get_stock_board("   "), {"fabrics": [], "more": False})

	def test_a_colour_opens_its_dias_and_stays_in_my_recent(self):
		make_fabric("TRUE NAVY", "68OW", 760)
		wide = make_fabric("TRUE NAVY", "72OW", 900)
		make_fabric("BLACK", "68OW", 20)

		frappe.set_user(REP)
		dias = api.get_colour_stock(FABRIC, "TRUE NAVY", "Kg")["dias"]
		self.assertEqual((dias[0]["name"], dias[0]["width"], dias[0]["available"]), (wide, "72OW", 900))
		self.assertEqual(len(dias), 2)

		pairs = frappe.as_json([[FABRIC, "BLACK"], [FABRIC, "TRUE NAVY"], [FABRIC, "GONE"]])
		recent = api.get_recent_stock(pairs)
		self.assertEqual(
			[(r["fabric"], r["colour"], r["available"]) for r in recent],
			[(FABRIC, "BLACK", 20), (FABRIC, "TRUE NAVY", 1660)],
		)
		with self.assertRaises(frappe.ValidationError):
			api.get_recent_stock('{"fabric": "x"}')

	def test_an_item_without_a_commercial_name_opens_its_dias(self):
		make_stock_item("SOTB-PLAIN", "SOTEST PLAIN KNIT", color="WHITE", width="60OW", stock_uom="Kg")
		frappe.set_user(REP)
		card = self.card("sotest plain", "SOTEST PLAIN KNIT")
		dias = api.get_colour_stock(card["fabric"], card["rows"][0]["colour"], card["uom"])["dias"]
		self.assertEqual([dia["name"] for dia in dias], ["SOTB-PLAIN"])

	def test_a_lead_or_deal_picks_only_what_is_sold(self):
		sold, unsold = make_fabric("RED", "60OW"), make_fabric("RED", "72OW")
		frappe.db.set_value("Item", unsold, "is_sales_item", 0)
		frappe.set_user(REP)
		self.assertEqual(self.card("sotest mars red")["rows"][0]["items"], 2)
		found = deal_api.get_deal_fabrics(text="sotest mars red")
		self.assertEqual((found["fabrics"][0]["rows"][0]["items"], found["more"]), (1, False))
		dias = deal_api.get_deal_colour(FABRIC, "Kg", "RED")["dias"]
		self.assertEqual([dia["name"] for dia in dias], [sold])

	def test_the_board_needs_a_sales_role(self):
		frappe.set_user(NO_STOCK)
		for call in (
			lambda: api.get_stock_board("mars"),
			api.get_stock_chips,
			lambda: api.get_recent_stock("[]"),
			lambda: api.get_colour_stock(FABRIC, "WHITE", "Kg"),
		):
			with self.assertRaises(frappe.PermissionError):
				call()
