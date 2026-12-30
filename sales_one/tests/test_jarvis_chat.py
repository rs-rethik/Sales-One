"""Sales One's questions to Jarvis, with a stand-in for the Jarvis app: these run on a site without it."""

import sys
from types import ModuleType
from unittest.mock import Mock, patch

import frappe
from frappe.tests.utils import FrappeTestCase

from sales_one import jarvis_chat, stock_jarvis


class TestJarvisChat(FrappeTestCase):
	def setUp(self):
		self.api = ModuleType("jarvis.chat.api")
		self.api.send_message = Mock(
			return_value={"ok": True, "conversation_id": "C", "message_id": "Q", "run_id": "R"}
		)
		names = {name: ModuleType(name) for name in ("jarvis", "jarvis.chat")}
		stand_in = patch.dict(sys.modules, {**names, "jarvis.chat.api": self.api})
		stand_in.start()
		self.addCleanup(stand_in.stop)

	def replies(self, *rows):
		asked = {"name": "Q", "role": "user", "content": "the question"}
		older = {"name": "A0", "role": "assistant", "content": "an older reply"}
		self.api.get_conversation = Mock(return_value={"messages": [older, asked, *rows]})

	def test_a_question_goes_with_its_skill_and_a_refusal_is_told_in_words(self):
		sent = jarvis_chat.send("a-skill", "navy 500 kg", "")
		self.assertEqual(sent, {"ok": True, "conversation": "C", "message": "Q", "run": "R"})
		self.assertEqual(
			self.api.send_message.call_args.kwargs,
			{"conversation": None, "message": "/a-skill navy 500 kg"},
		)
		self.api.send_message.return_value = {"ok": False, "reason": "usage_limit"}
		self.assertEqual(
			jarvis_chat.send("a-skill", "x"),
			{"ok": False, "message": "You have reached your Jarvis usage limit."},
		)
		# Jarvis took the words as a yes to a change waiting in the chat: not an answer
		self.api.send_message.return_value = {"ok": True, "confirmed": True}
		self.assertFalse(jarvis_chat.send("a-skill", "yes")["ok"])

	def test_a_reply_is_read_once_it_is_finished(self):
		self.replies()
		self.assertEqual(jarvis_chat.reply("C", "Q"), ({"done": False, "text": ""}, ""))
		self.replies({"name": "A", "role": "assistant", "content": "Checking the", "streaming": 1})
		self.assertEqual(jarvis_chat.reply("C", "Q")[0], {"done": False, "text": "Checking the"})
		content = 'Done.\n```report-recipe\n{"doctype": "Item", "sort": {"column": 0}}\n```'
		self.replies(
			{"name": "T", "role": "tool", "content": "", "tool_status": "pending"},
			{"name": "A", "role": "assistant", "content": content},
		)
		shown, whole = jarvis_chat.reply("C", "Q")
		self.assertEqual((shown["done"], shown["text"], shown["needs_approval"]), (True, "Done.", True))
		self.assertEqual(
			jarvis_chat.block("report-recipe", whole), {"doctype": "Item", "sort": {"column": 0}}
		)
		self.assertIsNone(jarvis_chat.block("stock-request", whole))
		self.assertRaises(frappe.DoesNotExistError, jarvis_chat.reply, "C", "ANOTHER")

	def test_ask_ai_on_stock_still_draws_its_card(self):
		content = 'Yes.\n```stock-request\n{"fabric": "MARS", "colour": "NAVY", "quantity": 5}\n```'
		self.replies({"name": "A", "role": "assistant", "content": content})
		with (
			patch("sales_one.stock_jarvis.is_ready", return_value=True),
			patch("sales_one.stock_ask.card", return_value={"found": True, "fabric": "MARS"}) as card,
		):
			answer = stock_jarvis.answer("C", "Q")
			self.assertEqual(stock_jarvis.ask(" mars navy ")["run"], "R")
		self.assertEqual((answer["text"], answer["card"]["fabric"]), ("Yes.", "MARS"))
		self.assertEqual(card.call_args.args[0]["colour"], "NAVY")
