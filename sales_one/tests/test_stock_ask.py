import frappe
from frappe.tests.utils import FrappeTestCase

from sales_one.api import stock as api
from sales_one.tests.test_stock import HSN, NO_STOCK, REP, STORES, reserve
from sales_one.tests.test_stock_board import FABRIC, make_fabric
from sales_one.tests.utils import ai_answers, make_user


def asks(fabric: str = "", colour: str = "", quantity: float = 0, unit: str = "", **more) -> dict:
	"""What the AI reads from a question."""
	return {
		"about_stock": True,
		"fabric": fabric,
		"colour": colour,
		"dia": "",
		"quantity": quantity,
		"unit": unit,
		**more,
	}


class TestStockAsk(FrappeTestCase):
	def setUp(self):
		meta = frappe.get_meta("Item")
		if not all(meta.has_field(f) for f in ("commercial_name", "color", "width")):
			self.skipTest("this site's Item has no commercial name, colour and width")
		frappe.db.savepoint("stock_ask_test")
		if not frappe.db.exists("GST HSN Code", HSN):
			frappe.get_doc({"doctype": "GST HSN Code", "hsn_code": HSN}).insert(ignore_permissions=True)
		make_user(REP, "Sales One User", "Sales User")
		make_user(NO_STOCK, "Sales One User")
		self.narrow = make_fabric("TRUE NAVY", "68OW", 760)
		self.wide = make_fabric("TRUE NAVY", "72OW", 550)
		make_fabric("RAMA BLUE", "68OW", 90)
		make_fabric("FRENCH WINE", "68OW")
		# the collar shares the fabric's name and colour, and sells in pieces
		make_fabric("TRUE NAVY", "16.75X3.5", 4000, fabric="SOTEST MARS 200 COLLAR", uom="Nos")
		frappe.set_user(REP)

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="stock_ask_test")

	def test_the_answer_is_erpnexts_stock_against_what_was_asked(self):
		frappe.set_user("Administrator")
		reserve(self.narrow, STORES, 60)
		frappe.set_user(REP)

		with ai_answers(asks("sotest mars 200", "navy", 500, "kg")):
			answer = api.ask_stock("sotest mars navy 500 kg")
		self.assertEqual((answer["fabric"], answer["colour"], answer["uom"]), (FABRIC, "TRUE NAVY", "Kg"))
		self.assertEqual((answer["available"], answer["in_stock"]), (1250, 1310))
		self.assertEqual((answer["verdict"], answer["asked"], answer["short_by"]), ("Can supply", 500, 0))
		# the dias, the one with the most to sell first: it is the one a quotation starts with
		self.assertEqual([dia["name"] for dia in answer["dias"]], [self.narrow, self.wide])

		with ai_answers(asks("sotest mars 200", "navy", 2000, "kg")):
			answer = api.ask_stock("sotest mars navy 2000 kg")
		self.assertEqual((answer["verdict"], answer["short_by"]), ("Short", 750))

	def test_a_follow_up_gives_the_ai_the_request_before(self):
		previous = asks("sotest mars 200", "navy", 500, "kg")
		with ai_answers(asks("sotest mars 200", "rama blue", 500, "kg")) as ai:
			answer = api.ask_stock("what about rama blue?", frappe.as_json(previous))
		sent = ai.call_args.args[1]
		self.assertIn("fabric: sotest mars 200", sent)
		self.assertIn("New message: what about rama blue?", sent)
		self.assertEqual(
			(answer["colour"], answer["verdict"], answer["short_by"]), ("RAMA BLUE", "Short", 410)
		)

	def test_no_quantity_gives_the_stock_status_and_pieces_find_the_collar(self):
		with ai_answers(asks("sotest mars 200", "rama blue")):
			self.assertEqual(api.ask_stock("sotest mars rama blue")["verdict"], "Low stock")
		with ai_answers(asks("sotest mars 200", "french wine", 10, "kg")):
			self.assertEqual(api.ask_stock("sotest mars wine 10 kg")["verdict"], "Out of stock")
		with ai_answers(asks("sotest mars 200", "navy", 1000, "pcs")):
			answer = api.ask_stock("sotest mars navy collar 1000 pcs")
		self.assertEqual(
			(answer["fabric"], answer["uom"], answer["verdict"]),
			("SOTEST MARS 200 COLLAR", "Nos", "Can supply"),
		)

	def test_a_dia_in_the_question_narrows_the_answer(self):
		with ai_answers(asks("sotest mars 200", "navy", dia="72OW")):
			answer = api.ask_stock("sotest mars navy 72")
		self.assertEqual(([dia["name"] for dia in answer["dias"]], answer["available"]), ([self.wide], 550))

	def test_what_is_not_about_stock_or_not_found_says_so(self):
		with ai_answers(asks(about_stock=False)):
			self.assertFalse(api.ask_stock("what is the weather")["found"])
		with ai_answers(asks("sotest nosuchfabric", "navy")):
			answer = api.ask_stock("nosuchfabric navy")
		self.assertEqual((answer["found"], "nosuchfabric" in answer["message"]), (False, True))
		with self.assertRaises(frappe.ValidationError):
			api.ask_stock("   ")

	def test_alternatives_are_the_other_colours_with_stock(self):
		rows = api.get_stock_alternatives(FABRIC, "FRENCH WINE", "Kg")["rows"]
		self.assertEqual(sorted(row["colour"] for row in rows), ["RAMA BLUE", "TRUE NAVY"])

	def test_asking_needs_a_sales_role(self):
		frappe.set_user(NO_STOCK)
		with ai_answers(asks("sotest mars 200")), self.assertRaises(frappe.PermissionError):
			api.ask_stock("sotest mars")
		with self.assertRaises(frappe.PermissionError):
			api.get_stock_alternatives(FABRIC, "WHITE", "Kg")
