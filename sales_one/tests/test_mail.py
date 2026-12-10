"""Email in Sales One's Chat (sales_one/mail.py, mail_send.py, mail_threads.py): who sees a mailbox
(Sales One Settings), threads, read state, replies and filling older mail's threads."""

from datetime import timedelta
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import now_datetime

from sales_one.tests.utils import ai_answers, make_user

REP = "sales.one.mail@example.com"
OTHER = "sales.one.mail.other@example.com"
ACCOUNT = "_Sales One Test Mailbox"
ADDRESS = "sales.one.mailbox@example.com"
CUSTOMER = "buyer@example.com"


class TestMail(FrappeTestCase):
	def setUp(self):
		frappe.db.savepoint("sales_one_mail_test")
		self.addCleanup(frappe.db.rollback, save_point="sales_one_mail_test")
		self.addCleanup(frappe.set_user, "Administrator")
		from sales_one import mail

		self.addCleanup(mail.clear_access)
		make_user(REP, "Sales One User", "Sales User")
		make_user(OTHER, "Sales One User", "Sales User")
		if not frappe.db.exists("Email Account", ACCOUNT):
			# inserted as is: the account's own checks would try to log in to a mail server
			frappe.get_doc(
				{
					"doctype": "Email Account",
					"email_account_name": ACCOUNT,
					"email_id": ADDRESS,
					"enable_outgoing": 1,
				}
			).db_insert()
		self._share([REP])
		self.start = now_datetime() - timedelta(hours=3)
		self.n = 0

	def test_only_the_mailboxs_users_see_it(self):
		first = self._mail("Price for 30s combed")
		from sales_one.api import mail as api

		frappe.set_user(REP)
		self.assertEqual([m["name"] for m in api.get_mailboxes()], [ACCOUNT])
		self.assertEqual(api.get_thread(first)["subject"], "Price for 30s combed")
		frappe.set_user(OTHER)
		self.assertEqual(api.get_mailboxes(), [])
		self.assertEqual(api.get_threads()["threads"], [])
		with self.assertRaises(frappe.PermissionError):
			api.get_thread(first)
		with self.assertRaises(frappe.PermissionError):
			api.get_threads(account=ACCOUNT)

	def test_the_app_search_finds_mail_only_in_the_users_mailboxes(self):
		first = self._mail("Price for 30s combed")
		self._mail("Following up", minutes=5, in_reply_to=first)
		from sales_one import search

		frappe.set_user(REP)
		found = search.everything("30s combed")["mails"]
		self.assertEqual([t.thread for t in found], [first])
		# the whole thread is counted, not only the mail that matched
		self.assertEqual(found[0]["count"], 2)
		frappe.set_user(OTHER)
		self.assertEqual(search.everything("30s combed")["mails"], [])

	def test_suggestions_answer_the_customer_and_drop_made_up_numbers(self):
		first = self._mail("Price for 30s combed")
		self._mail("Following up", minutes=5, in_reply_to=first)
		from sales_one.api import mail as api

		replies = ["We'll check the rate and come back today.", "The rate is 262 per kg.", "Mail 2 noted."]
		frappe.set_user(REP)
		with ai_answers({"replies": replies}) as ai:
			# 262 is in no data and not in the customer's mail: that reply is dropped
			self.assertEqual(api.suggest_replies(first), [replies[0], replies[2]])
		# both mails came after the rep's last reply: both are what a reply answers
		self.assertIn("CUSTOMER'S LATEST:\nMail 1\nMail 2", ai.call_args.args[1])
		frappe.set_user(OTHER)
		with ai_answers({"replies": replies}), self.assertRaises(frappe.PermissionError):
			api.suggest_replies(first)

	def test_no_suggestions_once_the_rep_has_answered(self):
		first = self._mail("Price for 30s combed")
		self._mail("Re: Price for 30s combed", minutes=5, in_reply_to=first, received=False)
		from sales_one.api import mail as api

		frappe.set_user(REP)
		with ai_answers({"replies": ["Thanks"]}) as ai, self.assertRaises(frappe.ValidationError):
			api.suggest_replies(first)
		ai.assert_not_called()

	def test_taking_a_user_off_the_mailbox_hides_it(self):
		self._mail("Hello")
		from sales_one.api import mail as api

		self._share([OTHER])
		frappe.set_user(REP)
		self.assertEqual(api.get_mailboxes(), [])
		frappe.set_user(OTHER)
		self.assertEqual(api.get_counts(), {"all": 1, "unread": 1})

	def test_replies_join_the_thread_and_reading_clears_unread(self):
		first = self._mail("Order 4417 status")
		self._mail("Re: Order 4417 status", minutes=5, in_reply_to=first, received=False)
		answer = self._mail("Re: Order 4417 status", minutes=9, in_reply_to=first)
		self._mail("Another enquiry", minutes=12)
		from sales_one.api import mail as api

		frappe.set_user(REP)
		rows = api.get_threads()["threads"]
		self.assertEqual(len(rows), 2)
		order = next(r for r in rows if r.thread == first)
		self.assertEqual((order["count"], order.unread, order.name), (3, 2, answer))
		self.assertEqual(order.subject, "Order 4417 status")
		self.assertEqual(api.get_counts(), {"all": 2, "unread": 2})
		self.assertEqual(len(api.get_threads(unread=1, search="4417")["threads"]), 1)

		api.mark_seen(first)
		self.assertEqual(api.get_counts()["unread"], 1)
		self.assertEqual([m.name for m in api.get_thread(first)["mails"]][-1], answer)

	def test_a_reply_goes_from_the_mailbox_to_the_sender(self):
		first = self._mail("Sample request", cc="purchase@example.com")
		from sales_one.api import mail as api

		frappe.set_user(REP)
		with patch("frappe.core.doctype.communication.communication.Communication.send_email"):
			made = api.reply(first, text="Sending today.\nRegards", reply_all=1)
		row = frappe.db.get_value(
			"Communication",
			made["name"],
			["sender", "recipients", "cc", "subject", "email_account", "sales_one_thread", "content"],
			as_dict=True,
		)
		self.assertEqual((row.sender, row.recipients), (ADDRESS, CUSTOMER))
		self.assertEqual(row.cc, "purchase@example.com")
		self.assertEqual(
			(row.subject, row.email_account, row.sales_one_thread), ("Re: Sample request", ACCOUNT, first)
		)
		self.assertIn("Sending today.<br>Regards", row.content)
		frappe.set_user(OTHER)
		with self.assertRaises(frappe.PermissionError):
			api.reply(first, text="Not mine")

	def test_a_new_email_goes_from_the_mailbox_in_a_thread_of_its_own(self):
		from sales_one.api import mail as api

		frappe.set_user(REP)
		with patch("frappe.core.doctype.communication.communication.Communication.send_email"):
			made = api.send_new(
				ACCOUNT, "buyer@example.com, purchase@example.com", "Rate for 30s", "Dear Sir,\nRates below."
			)
		row = frappe.db.get_value(
			"Communication",
			made["thread"],
			["sender", "recipients", "subject", "email_account", "sales_one_thread", "content"],
			as_dict=True,
		)
		self.assertEqual((row.sender, row.subject), (ADDRESS, "Rate for 30s"))
		self.assertEqual(row.recipients, "buyer@example.com, purchase@example.com")
		self.assertEqual((row.email_account, row.sales_one_thread), (ACCOUNT, made["thread"]))
		self.assertIn("Dear Sir,<br>Rates below.", row.content)
		self.assertEqual(api.get_thread(made["thread"])["subject"], "Rate for 30s")

	def test_a_new_email_needs_the_users_mailbox_and_good_addresses(self):
		from sales_one.api import mail as api

		frappe.set_user(REP)
		with self.assertRaises(frappe.InvalidEmailAddressError):
			api.send_new(ACCOUNT, "not an address", "Rate", "Hello")
		with self.assertRaisesRegex(frappe.ValidationError, "subject"):
			api.send_new(ACCOUNT, CUSTOMER, " ", "Hello")
		frappe.set_user(OTHER)
		with self.assertRaises(frappe.PermissionError):
			api.send_new(ACCOUNT, CUSTOMER, "Rate", "Hello")

	def test_a_reply_can_answer_an_earlier_mail(self):
		first = self._mail("Sample request", cc="purchase@example.com")
		ours = self._mail("Re: Sample request", minutes=3, in_reply_to=first, received=False)
		other = self._mail("Another thread")
		from sales_one.api import mail as api

		frappe.set_user(REP)
		with patch("frappe.core.doctype.communication.communication.Communication.send_email"):
			made = api.reply(first, text="Adding purchase again.", reply_all=1, mail=first)
			with self.assertRaises(frappe.PermissionError):
				api.reply(first, text="Wrong thread", mail=other)
		row = frappe.db.get_value(
			"Communication",
			made["name"],
			["recipients", "cc", "in_reply_to", "sales_one_thread"],
			as_dict=True,
		)
		# the last mail is ours, with no Cc: the people come from the mail that was answered
		self.assertNotEqual(first, ours)
		self.assertEqual((row.recipients, row.cc), (CUSTOMER, "purchase@example.com"))
		self.assertEqual((row.in_reply_to, row.sales_one_thread), (first, first))

	def test_older_mail_gets_its_threads(self):
		first = self._mail("Lab dip")
		second = self._mail("Re: Lab dip", minutes=3, in_reply_to=first, received=False)
		third = self._mail("Re: Lab dip", minutes=6, in_reply_to=second)
		for name in (first, second, third):
			frappe.db.set_value("Communication", name, "sales_one_thread", None, update_modified=False)
		from sales_one.mail_threads import fill_threads

		with patch("frappe.db.commit"):
			fill_threads()
		threads = frappe.get_all(
			"Communication", filters={"name": ["in", [first, second, third]]}, pluck="sales_one_thread"
		)
		self.assertEqual(set(threads), {first})

	def test_a_user_is_listed_once_per_mailbox(self):
		settings = frappe.get_single("Sales One Settings")
		settings.append("mailboxes", {"email_account": ACCOUNT, "user": REP})
		with self.assertRaises(frappe.ValidationError):
			settings.save()

	def _share(self, users: list[str]):
		settings = frappe.get_single("Sales One Settings")
		settings.set("mailboxes", [{"email_account": ACCOUNT, "user": u} for u in users])
		settings.save()

	def _mail(self, subject, minutes=0, in_reply_to=None, received=True, cc=None) -> str:
		self.n += 1
		doc = frappe.get_doc(
			{
				"doctype": "Communication",
				"communication_medium": "Email",
				"communication_type": "Communication",
				"sent_or_received": "Received" if received else "Sent",
				"subject": subject,
				"content": f"<p>Mail {self.n}</p>",
				"sender": CUSTOMER if received else ADDRESS,
				"recipients": ADDRESS if received else CUSTOMER,
				"cc": cc,
				"email_account": ACCOUNT,
				"in_reply_to": in_reply_to,
				"communication_date": self.start + timedelta(minutes=minutes),
				"seen": 0 if received else 1,
			}
		)
		doc.flags.in_receive = True  # as an incoming mail: no address checks, no sending
		doc.insert(ignore_permissions=True)
		return doc.name
