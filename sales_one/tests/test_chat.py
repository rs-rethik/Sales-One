"""The Chat screen (sales_one/chat.py) on Pranera Connect's chats: the list with unread counts, the
filter chips, the inboxes a user may pick, and the patch that adds the AI's new tags."""

from datetime import timedelta
from unittest import skipUnless

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import now_datetime

from sales_one.tests.utils import ai_answers, make_user

INSTALLED = "periskope_connector" in frappe.get_installed_apps()
REP = "sales.one.chat@example.com"
NO_ROLE = "sales.one.chat.norole@example.com"
MINE = "919600031111"
OTHER = "919600032222"


@skipUnless(INSTALLED, "Chat needs Pranera Connect")
class TestChat(FrappeTestCase):
	def setUp(self):
		from periskope_connector import numbers
		from periskope_connector.tests.utils import isolate

		isolate(self, "sales_one_chat_test")
		self.addCleanup(frappe.set_user, "Administrator")
		for number in (MINE, OTHER):
			numbers.ensure(number)
		make_user(REP, "Sales One User", "Sales User")
		make_user(NO_ROLE, "Sales User")
		agent = frappe.new_doc("Periskope Agent")
		agent.user = REP
		agent.is_active = 1
		agent.append("numbers", {"whatsapp_number": MINE})
		agent.insert(ignore_permissions=True)
		for tag in ("stock_enquiry", "price_enquiry", "order_status"):
			if not frappe.db.exists("Periskope Tag", tag):
				frappe.get_doc({"doctype": "Periskope Tag", "tag_name": tag, "active": 1}).insert(
					ignore_permissions=True
				)
		self.start = now_datetime() - timedelta(hours=2)
		self.n = 0

	def test_the_list_shows_my_numbers_chats_with_their_unread_counts(self):
		waiting = self._chat("919600030001")
		self._message(waiting, 0)
		self._message(waiting, 1)
		answered = self._chat("919600030002")
		self._message(answered, 0)
		self._message(answered, 2, "Outgoing")
		elsewhere = self._chat("919600030003", OTHER)
		self._message(elsewhere, 0)

		frappe.set_user(REP)
		from sales_one.api import chat

		# chats on the site's own numbers may reach this user too: the test number's only
		rows = {row.name: row for row in chat.get_chats(number=MINE)["chats"]}
		self.assertEqual(set(rows), {waiting, answered})
		self.assertEqual((rows[waiting].unread, rows[waiting].unread_count), (True, 2))
		self.assertEqual(rows[answered].unread_count, 0)
		self.assertEqual(chat.get_chat(waiting).unread_count, 2)
		# the forward sheet finds a chat of the number by its contact's number
		found = chat.get_chats(number=MINE, search="919600030001")["chats"]
		self.assertEqual([row.name for row in found], [waiting])
		# a number not given to the user: none of its chats
		self.assertEqual(chat.get_chats(number=OTHER)["chats"], [])
		with self.assertRaises(frappe.PermissionError):
			chat.get_chat(elsewhere)

	def test_chips_count_and_filter_by_tag_and_unread(self):
		stock = self._chat("919600030011")
		self._message(stock, 0, ai_category="stock_enquiry")
		price = self._chat("919600030012")
		self._message(price, 0, ai_category="price_enquiry")
		self._message(price, 1, "Outgoing")

		frappe.set_user(REP)
		from sales_one.api import chat

		counts = chat.get_counts(number=MINE)
		self.assertEqual((counts["all"], counts["unread"]), (2, 1))
		self.assertEqual(counts["tags"], {"stock_enquiry": 1, "price_enquiry": 1, "order_status": 0})
		self.assertEqual(
			[row.name for row in chat.get_chats(number=MINE, tag="price_enquiry")["chats"]], [price]
		)
		self.assertEqual([row.name for row in chat.get_chats(number=MINE, unread=1)["chats"]], [stock])

	def test_the_info_screen_lists_the_chats_files(self):
		mine = self._chat("919600030021")
		self._message(mine, 0)
		self._message(mine, 1, message_type="image", media_path="https://files.example.com/a.jpg")
		self._message(mine, 2, message_type="document", media_path="https://files.example.com/b.pdf")
		self._message(mine, 3, message_type="document", media_path="https://files.example.com/c.pdf")
		self._message(mine, 4, message_type="image", media_path="", is_deleted=1)
		elsewhere = self._chat("919600030022", OTHER)

		frappe.set_user(REP)
		from sales_one.api import chat

		info = chat.get_chat_info(mine)
		self.assertEqual(info["chat"].name, mine)
		self.assertEqual((info["media_count"], info["docs_count"]), (1, 2))
		self.assertEqual(info["media"][0].message_type, "image")
		self.assertIsNone(info["record"])
		with self.assertRaises(frappe.PermissionError):
			chat.get_chat_info(elsewhere)

	def test_the_panel_shows_the_linked_deals_open_tasks(self):
		from sales_one.tests.test_today import make_deal, make_task

		deal = make_deal(REP, "Chat Panel Garments")
		make_task(REP, "Send the swatch", now_datetime(), deal)
		make_task(REP, "Already done", now_datetime(), deal, status="Done")
		linked, unlinked = self._chat("919600030031"), self._chat("919600030032")
		frappe.db.set_value("Periskope Chat", linked, "crm_deal", deal)
		elsewhere = self._chat("919600030033", OTHER)

		frappe.set_user(REP)
		from sales_one.api import chat

		panel = chat.get_chat_panel(linked)
		self.assertEqual(panel["record"]["name"], deal)
		self.assertEqual([task.title for task in panel["tasks"]], ["Send the swatch"])
		self.assertIsNone(panel["customer"])
		empty = chat.get_chat_panel(unlinked)
		self.assertEqual((empty["record"], empty["tasks"], empty["customer"]), (None, [], None))
		with self.assertRaises(frappe.PermissionError):
			chat.get_chat_panel(elsewhere)

	def test_the_inboxes_menu_lists_only_my_numbers(self):
		frappe.set_user(REP)
		from sales_one.api import chat

		self.assertEqual([inbox["name"] for inbox in chat.get_inboxes()], [MINE])

	def test_a_user_without_sales_one_is_refused(self):
		frappe.set_user(NO_ROLE)
		from sales_one.api import chat

		for call in (chat.get_chats, chat.get_counts, chat.get_inboxes):
			with self.subTest(call=call.__name__), self.assertRaises(frappe.PermissionError):
				call()

	def test_suggestions_answer_what_the_customer_wrote_since_the_reply(self):
		chat_name = self._chat("919600030004")
		self._message(chat_name, 0, body="Hi")
		self._message(chat_name, 1, "Outgoing", body="Hello, how can I help?")
		self._message(chat_name, 2, body="Is 30s combed in stock?")
		from sales_one.api import chat

		frappe.set_user(REP)
		with ai_answers({"replies": ["Yes, it is. How many kg do you need?", "We have 500 kg."]}) as ai:
			# 500 is in no data and not in the customer's words: dropped
			self.assertEqual(chat.suggest_replies(chat_name), ["Yes, it is. How many kg do you need?"])
		self.assertIn("CUSTOMER'S LATEST:\nIs 30s combed in stock?", ai.call_args.args[1])
		self.assertIn("Rep: Hello, how can I help?", ai.call_args.args[1])

		self._message(chat_name, 3, "Outgoing", body="Yes, it is.")
		with ai_answers({"replies": ["Thanks"]}), self.assertRaises(frappe.ValidationError):
			chat.suggest_replies(chat_name)

	def test_suggestions_only_in_my_numbers_chats(self):
		elsewhere = self._chat("919600030005", OTHER)
		self._message(elsewhere, 0)
		from sales_one.api import chat

		frappe.set_user(REP)
		with ai_answers({"replies": ["Yes"]}) as ai, self.assertRaises(frappe.PermissionError):
			chat.suggest_replies(elsewhere)
		ai.assert_not_called()

	def _chat(self, contact: str, number: str = MINE) -> str:
		return (
			frappe.get_doc(
				{
					"doctype": "Periskope Chat",
					"chat_id": f"{contact}@c.us",
					"whatsapp_number": number,
					"org_phone": number,
					"status": "Open",
				}
			)
			.insert(ignore_permissions=True)
			.name
		)

	def _message(self, chat: str, minutes: int, direction: str = "Incoming", **values):
		self.n += 1
		row = frappe.db.get_value("Periskope Chat", chat, ["chat_id", "whatsapp_number"], as_dict=True)
		frappe.get_doc(
			{
				"doctype": "Periskope Message",
				"message_id": f"sales_one_{self.n}_{frappe.generate_hash(length=6)}",
				"periskope_chat": chat,
				"chat_id": row.chat_id,
				"whatsapp_number": row.whatsapp_number,
				"org_phone": row.whatsapp_number,
				"direction": direction,
				"message_type": "text",
				"body": "Is 30s combed in stock?",
				"message_timestamp": self.start + timedelta(minutes=minutes),
				**values,
			}
		).insert(ignore_permissions=True)
		# the chat's last message, unread state and preview, as a webhook would leave them
		from periskope_connector.chat import refresh

		refresh(chat)


@skipUnless(INSTALLED, "The tags are Pranera Connect's")
class TestChatTagsPatch(FrappeTestCase):
	def setUp(self):
		frappe.db.savepoint("sales_one_chat_tags_test")
		self.addCleanup(frappe.db.rollback, save_point="sales_one_chat_tags_test")

	def test_adds_the_new_tags_turns_off_the_old_ones_and_runs_again(self):
		from sales_one.patches import add_chat_tags

		for name in add_chat_tags.REPLACED:
			if not frappe.db.exists("Periskope Tag", name):
				frappe.get_doc({"doctype": "Periskope Tag", "tag_name": name, "active": 1}).insert(
					ignore_permissions=True
				)
		add_chat_tags.execute()
		frappe.db.set_value("Periskope Tag", "stock_enquiry", "description", "edited by a manager")
		add_chat_tags.execute()

		for name, _description, _group in add_chat_tags.NEW_TAGS:
			self.assertEqual(frappe.db.get_value("Periskope Tag", name, "active"), 1)
		for name in add_chat_tags.REPLACED:
			self.assertEqual(frappe.db.get_value("Periskope Tag", name, "active"), 0)
		self.assertEqual(
			frappe.db.get_value("Periskope Tag", "stock_enquiry", "description"), "edited by a manager"
		)
