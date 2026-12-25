from contextlib import contextmanager
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from sales_one import stock_jarvis
from sales_one.api import stock as api
from sales_one.tests.test_stock import HSN, NO_STOCK, REP, STORES, reserve
from sales_one.tests.test_stock_board import FABRIC, make_fabric
from sales_one.tests.utils import make_user

CHAT = "JARVIS-CHAT-1"
QUESTION = "JARVIS-MSG-1"


def block(fabric: str = "", colour: str = "", quantity: float = 0, unit: str = "", dia: str = "") -> str:
	"""The block Jarvis ends a stock answer with."""
	request = {"fabric": fabric, "colour": colour, "dia": dia, "quantity": quantity, "unit": unit}
	return f"\n\n```stock-request\n{frappe.as_json(request)}\n```"


@contextmanager
def jarvis_replies(content: str, **reply):
	"""Jarvis is set up, takes the question and has this reply saved in the chat."""
	rows = [
		{"name": "JARVIS-MSG-0", "role": "assistant", "content": "an older reply"},
		{"name": QUESTION, "role": "user", "content": "the question"},
		{"name": "JARVIS-MSG-2", "role": "assistant", "content": content, **reply},
	]
	sent = {"ok": True, "conversation_id": CHAT, "message_id": QUESTION, "run_id": "run-1"}
	with (
		patch("sales_one.stock_jarvis.is_ready", return_value=True),
		patch("jarvis.chat.api.send_message", return_value=sent) as send,
		patch("jarvis.chat.api.get_conversation", return_value={"messages": rows}),
	):
		yield send


class TestStockAsk(FrappeTestCase):
	def setUp(self):
		meta = frappe.get_meta("Item")
		if not all(meta.has_field(f) for f in ("commercial_name", "color", "width")):
			self.skipTest("this site's Item has no commercial name, colour and width")
		if "jarvis" not in frappe.get_installed_apps():
			self.skipTest("Jarvis is not installed on this site")
		frappe.db.savepoint("stock_ask_test")
		if not frappe.db.exists("GST HSN Code", HSN):
			frappe.get_doc({"doctype": "GST HSN Code", "hsn_code": HSN}).insert(ignore_permissions=True)
		make_user(REP, "Sales One User", "Sales User")
		make_user(NO_STOCK, "Sales One User")
		self.narrow = make_fabric("TRUE NAVY", "68OW", 760)
		self.wide = make_fabric("TRUE NAVY", "72OW", 550)
		make_fabric("DU TRUE NAVY", "68OW", 5000)
		make_fabric("RAMA BLUE", "68OW", 90)
		make_fabric("FRENCH WINE", "68OW")
		# the collar shares the fabric's name and colour, and sells in pieces
		make_fabric("TRUE NAVY", "16.75X3.5", 4000, fabric="SOTEST MARS 200 COLLAR", uom="Nos")
		frappe.set_user(REP)

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="stock_ask_test")

	def answer(self, content: str, **reply) -> dict:
		with jarvis_replies(content, **reply):
			return api.get_stock_answer(CHAT, QUESTION)

	def test_the_question_goes_to_jarvis_with_the_stock_skill(self):
		with jarvis_replies("") as send:
			sent = api.ask_stock("  sotest mars navy 500 kg ", CHAT)
		self.assertEqual(
			send.call_args.kwargs,
			{"conversation": CHAT, "message": "/sales-stock-check sotest mars navy 500 kg"},
		)
		self.assertEqual(sent, {"ok": True, "conversation": CHAT, "message": QUESTION, "run": "run-1"})
		with self.assertRaises(frappe.ValidationError):
			api.ask_stock("   ")

	def test_a_refusal_of_jarvis_is_told_in_words(self):
		with jarvis_replies("") as send:
			send.return_value = {"ok": False, "reason": "usage_limit"}
			self.assertEqual(
				api.ask_stock("sotest mars"),
				{"ok": False, "message": "You have reached your Jarvis usage limit."},
			)
			# Jarvis took the words as a yes to a change waiting in the chat: not an answer
			send.return_value = {"ok": True, "confirmed": True}
			self.assertFalse(api.ask_stock("yes")["ok"])

	def test_the_card_is_erpnexts_stock_for_what_jarvis_names(self):
		frappe.set_user("Administrator")
		reserve(self.narrow, STORES, 60)
		frappe.set_user(REP)

		reply = self.answer("Yes, 1,250 Kg is available." + block(FABRIC, "TRUE NAVY", 500, "kg"))
		card = reply["card"]
		# the reply is shown without the block; the card has the colour named, not "DU TRUE NAVY"
		self.assertEqual((reply["done"], reply["text"]), (True, "Yes, 1,250 Kg is available."))
		self.assertEqual((card["fabric"], card["colour"], card["uom"]), (FABRIC, "TRUE NAVY", "Kg"))
		self.assertEqual((card["available"], card["in_stock"]), (1250, 1310))
		self.assertEqual((card["verdict"], card["asked"], card["short_by"]), ("Can supply", 500, 0))
		# the dias, the one with the most to sell first: it is the one a quotation starts with
		self.assertEqual([dia["name"] for dia in card["dias"]], [self.narrow, self.wide])

		card = self.answer("Short." + block(FABRIC, "TRUE NAVY", 2000, "kg"))["card"]
		self.assertEqual((card["verdict"], card["short_by"]), ("Short", 750))

	def test_short_names_no_quantity_a_dia_and_pieces(self):
		self.assertEqual(self.answer(block("sotest mars", "rama"))["card"]["verdict"], "Low stock")
		self.assertEqual(
			self.answer(block("sotest mars 200", "french wine", 10, "kg"))["card"]["verdict"], "Out of stock"
		)
		card = self.answer(block(FABRIC, "TRUE NAVY", dia="72OW"))["card"]
		self.assertEqual(([dia["name"] for dia in card["dias"]], card["available"]), ([self.wide], 550))
		card = self.answer(block("sotest mars 200", "true navy", 1000, "pcs"))["card"]
		self.assertEqual(
			(card["fabric"], card["uom"], card["verdict"]), ("SOTEST MARS 200 COLLAR", "Nos", "Can supply")
		)

	def test_a_reply_with_no_block_or_a_broken_one_has_no_card(self):
		for content in (
			"Arun Mills bought navy last month.",
			"Here." + block("sotest nosuchfabric", "navy"),
			"Here.\n```stock-request\n{not json}\n```",
			"Here.\n```stock-request\n[1, 2]\n```",
		):
			reply = self.answer(content)
			self.assertEqual((reply["done"], reply["card"]), (True, None), content)
		# Jarvis's own blocks, and a block still being written, are not shown
		self.assertEqual(
			stock_jarvis.readable('Done.\n```jarvis-goto\n{"x": 1}\n```\n```stock-requ'),
			"Done.",
		)
		self.assertEqual(stock_jarvis.readable('Done.\n```stock-request\n{"fabric": "MA'), "Done.")

	def test_a_reply_still_being_written_is_not_done(self):
		reply = self.answer("Checking the", streaming=1)
		self.assertEqual(reply, {"done": False, "text": "Checking the"})
		with jarvis_replies("x"), self.assertRaises(frappe.DoesNotExistError):
			api.get_stock_answer(CHAT, "JARVIS-MSG-OF-ANOTHER-CHAT")

	def test_a_failed_reply_and_a_proposed_change_are_told(self):
		self.assertEqual(self.answer("", error="gateway timeout")["error"], "gateway timeout")
		rows = {
			"messages": [
				{"name": QUESTION, "role": "user", "content": "q"},
				{"name": "T", "role": "tool", "content": "", "tool_status": "pending"},
				{"name": "A", "role": "assistant", "content": "I prepared a quotation."},
			]
		}
		with jarvis_replies(""), patch("jarvis.chat.api.get_conversation", return_value=rows):
			self.assertTrue(api.get_stock_answer(CHAT, QUESTION)["needs_approval"])

	def test_alternatives_are_the_other_colours_with_stock(self):
		rows = api.get_stock_alternatives(FABRIC, "FRENCH WINE", "Kg")["rows"]
		self.assertEqual(sorted(row["colour"] for row in rows), ["DU TRUE NAVY", "RAMA BLUE", "TRUE NAVY"])

	def test_asking_needs_a_sales_role_and_jarvis(self):
		# this user has no Jarvis role
		with self.assertRaises(frappe.PermissionError):
			api.ask_stock("sotest mars")
		with self.assertRaises(frappe.PermissionError):
			api.get_stock_answer(CHAT, QUESTION)
		frappe.set_user(NO_STOCK)
		with jarvis_replies("x"), self.assertRaises(frappe.PermissionError):
			api.ask_stock("sotest mars")
		with jarvis_replies("x"), self.assertRaises(frappe.PermissionError):
			api.get_stock_answer(CHAT, QUESTION)
