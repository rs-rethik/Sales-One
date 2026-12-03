"""Sales One's notifications (sales_one/notify.py) and the phone sender (sales_one/push.py).

No test reaches a push service: ``pywebpush.webpush`` is replaced, and the hooks' jobs are run directly."""

from unittest.mock import MagicMock, patch

import frappe
from frappe.tests.utils import FrappeTestCase
from pywebpush import WebPushException

from sales_one import notify, push, scope
from sales_one.api import notifications as api
from sales_one.tests.test_scope import (
	HEAD,
	LEAD,
	NORTH_HEAD,
	NORTH_ONE,
	NORTH_TWO,
	SOUTH_ONE,
	make_hierarchy,
	make_lead,
)

ENDPOINT = "https://fcm.googleapis.com/fcm/send/so-test-device"
NOTIFICATION = notify.NOTIFICATION


def add_device(user: str, endpoint: str = ENDPOINT) -> str:
	return push.register(user, endpoint, "p256dh-key", "auth-key", "Android", "test browser")


def rejected(status: int) -> WebPushException:
	return WebPushException("rejected", response=MagicMock(status_code=status))


class NotificationCase(FrappeTestCase):
	def setUp(self):
		frappe.db.savepoint("sales_one_notifications")
		make_hierarchy()
		frappe.set_user("Administrator")

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="sales_one_notifications")

	def told(self, user: str) -> list[dict]:
		return frappe.get_all(
			NOTIFICATION,
			filters={"user": user},
			fields=["kind", "title", "customer", "times", "push_status", "devices", "reference_name"],
			order_by="creation asc",
		)


class TestHooks(NotificationCase):
	def queued(self, action) -> list[tuple]:
		with patch.object(notify, "_queue") as queue:
			action()
		return [call.args for call in queue.call_args_list]

	def test_a_lead_made_for_someone_is_queued_for_them(self):
		calls = self.queued(lambda: make_lead("Hook One", owner=NORTH_ONE))
		self.assertIn("lead_assigned", [c[0] for c in calls if c[3] == NORTH_ONE])

	def test_a_lead_you_take_yourself_is_not_queued(self):
		frappe.set_user(NORTH_ONE)
		calls = self.queued(lambda: make_lead("Hook Mine", owner=NORTH_ONE))
		self.assertEqual([c for c in calls if c[3] == NORTH_ONE], [])

	def test_a_change_of_owner_is_queued_as_given(self):
		name = make_lead("Hook Given", owner=NORTH_ONE)

		def give():
			lead = frappe.get_doc(LEAD, name)
			lead.lead_owner = NORTH_TWO
			lead.save(ignore_permissions=True)

		calls = self.queued(give)
		self.assertIn(("reassigned", LEAD, name, NORTH_TWO), [c[:4] for c in calls])

	def test_a_save_that_keeps_the_owner_queues_nothing(self):
		name = make_lead("Hook Same", owner=NORTH_ONE)

		def rename():
			lead = frappe.get_doc(LEAD, name)
			lead.first_name = "Hook Same Again"
			lead.save(ignore_permissions=True)

		self.assertEqual(self.queued(rename), [])


class TestDeliver(NotificationCase):
	def setUp(self):
		super().setUp()
		self.lead = make_lead("Deliver One", owner=NORTH_ONE)
		frappe.db.set_value(LEAD, self.lead, "organization", "Deliver Textiles")

	def test_the_owner_is_told_with_the_customer_name(self):
		notify.deliver("lead_assigned", LEAD, self.lead, NORTH_ONE)
		row = self.told(NORTH_ONE)[0]
		self.assertEqual((row.title, row.customer), ("New lead assigned", "Deliver Textiles"))
		self.assertEqual(
			row.push_status, "Skipped"
		)  # phone notifications are off until the user turns them on

	def test_a_kind_the_user_turned_off_is_not_told(self):
		notify.save_settings(NORTH_ONE, {"lead_assigned": False})
		self.assertIsNone(notify.deliver("lead_assigned", LEAD, self.lead, NORTH_ONE))
		self.assertEqual(self.told(NORTH_ONE), [])

	def test_someone_who_does_not_reach_the_record_is_not_told(self):
		self.assertIsNone(notify.deliver("lead_assigned", LEAD, self.lead, SOUTH_ONE))
		self.assertEqual(self.told(SOUTH_ONE), [])

	def test_a_user_without_the_role_is_not_told(self):
		frappe.get_doc("User", NORTH_ONE).remove_roles("Sales One User")
		self.assertIsNone(notify.deliver("lead_assigned", LEAD, self.lead, NORTH_ONE))

	def test_the_same_record_twice_is_one_notification(self):
		notify.deliver("reassigned", LEAD, self.lead, NORTH_ONE)
		notify.deliver("lead_assigned", LEAD, self.lead, NORTH_ONE)
		self.assertEqual([row.kind for row in self.told(NORTH_ONE)], ["reassigned"])

	def test_the_assignment_an_owner_change_makes_is_not_a_second_one(self):
		self.assertIsNone(notify.deliver("lead_assigned", LEAD, self.lead, NORTH_ONE, from_todo=True))
		# someone assigned without being the owner is told
		self.assertTrue(notify.deliver("lead_assigned", LEAD, self.lead, NORTH_HEAD, from_todo=True))

	def test_the_phone_gets_the_title_and_customer_only(self):
		add_device(NORTH_ONE)
		notify.save_settings(NORTH_ONE, {"phone_notifications": True})
		with patch.object(push, "send_push", return_value=push._result("Sent", 1)) as send:
			notify.deliver("lead_assigned", LEAD, self.lead, NORTH_ONE)
		payload = send.call_args.args[1]
		self.assertEqual(payload["title"], "New lead assigned")
		self.assertEqual(payload["body"], "Deliver Textiles")
		self.assertEqual(payload["url"], f"/sales/lead/{self.lead}")
		self.assertEqual(payload["tag"], f"{LEAD}:{self.lead}")
		self.assertEqual(set(payload), {"id", "title", "body", "tag", "url", "renotify"})
		self.assertEqual(self.told(NORTH_ONE)[0].push_status, "Sent")

	def test_a_burst_of_assignments_is_one_line(self):
		notify.save_settings(NORTH_ONE, {"phone_notifications": True})
		with patch.object(push, "send_push", return_value=push._result("Sent", 1)) as send:
			for n in range(notify.BURST + 1):
				notify.deliver("lead_assigned", LEAD, make_lead(f"Burst {n}", owner=NORTH_ONE), NORTH_ONE)
		last = send.call_args.args[1]
		self.assertEqual(last["tag"], "assigned")
		self.assertEqual(last["url"], notify.LIST_URL)
		self.assertIn(str(notify.BURST + 1), last["title"])


class TestMessages(NotificationCase):
	def setUp(self):
		super().setUp()
		self.first = make_lead("Message One", owner=NORTH_ONE)
		self.second = make_lead("Message Two", owner=NORTH_ONE)
		notify.save_settings(NORTH_ONE, {"phone_notifications": True})
		frappe.cache.delete_value(f"sales_one_message_push:{NORTH_ONE}")

	def message(self, lead: str) -> dict:
		with (
			patch.object(notify, "_record_of_message", return_value=(LEAD, lead)),
			patch.object(push, "send_push", return_value=push._result("Sent", 1)) as send,
		):
			notify.deliver_message("MSG")
		return send.call_args.args[1]

	def test_messages_of_one_customer_share_a_notification(self):
		first = self.message(self.first)
		second = self.message(self.first)
		rows = self.told(NORTH_ONE)
		self.assertEqual([(row.kind, row.times) for row in rows], [("new_message", 2)])
		self.assertEqual((first["title"], first["renotify"]), ("New message", True))
		# the second one updates the line on screen without buzzing again
		self.assertEqual((second["title"], second["renotify"]), ("2 new messages", False))
		self.assertEqual(second["url"], f"/sales/lead/{self.first}")

	def test_messages_of_several_customers_are_one_line(self):
		self.message(self.first)
		self.message(self.first)
		payload = self.message(self.second)
		self.assertEqual(payload["title"], "3 new messages from 2 customers")
		self.assertEqual((payload["tag"], payload["url"]), ("messages", notify.LIST_URL))

	def test_a_read_notification_starts_a_new_count(self):
		self.message(self.first)
		notify.mark_read(NORTH_ONE, record=(LEAD, self.first))
		self.message(self.first)
		self.assertEqual([row.times for row in self.told(NORTH_ONE)], [1, 1])


class TestPush(NotificationCase):
	def setUp(self):
		super().setUp()
		self.device = add_device(NORTH_ONE)
		self.sleep = patch.object(push.time, "sleep").start()
		self.addCleanup(patch.stopall)

	def send(self, effect=None) -> frappe._dict:
		with patch("pywebpush.webpush", side_effect=effect) as webpush:
			result = push.send_push(NORTH_ONE, {"title": "New lead assigned", "tag": "CRM Lead:X"})
		self.calls = webpush.call_args_list
		return result

	def test_only_known_push_services_are_accepted(self):
		for endpoint in (
			"https://example.com/push",
			"http://fcm.googleapis.com/x",
			"https://fcm.googleapis.com.evil.io/x",
		):
			with self.assertRaises(frappe.ValidationError):
				add_device(NORTH_ONE, endpoint)
		self.assertTrue(add_device(NORTH_ONE, "https://web.push.apple.com/abc"))

	def test_a_send_is_urgent_and_short_lived(self):
		result = self.send()
		self.assertEqual((result.status, result.devices), ("Sent", 1))
		sent = self.calls[0].kwargs
		self.assertEqual(sent["headers"]["Urgency"], "high")
		self.assertEqual(sent["ttl"], push.TTL_SECONDS)
		self.assertTrue(frappe.db.get_value(push.DEVICE, self.device, "last_sent_on"))

	def test_a_device_that_is_gone_is_removed(self):
		result = self.send(rejected(410))
		self.assertEqual(result.status, "Failed")
		self.assertFalse(frappe.db.exists(push.DEVICE, self.device))

	def test_a_temporary_failure_is_tried_again(self):
		result = self.send([rejected(503), None])
		self.assertEqual((result.status, len(self.calls)), ("Sent", 2))
		self.sleep.assert_called_once()

	def test_a_device_that_keeps_failing_is_turned_off(self):
		for _n in range(push.MAX_FAILURES):
			self.send(rejected(500))
		device = frappe.db.get_value(push.DEVICE, self.device, ["enabled", "failures"], as_dict=True)
		self.assertEqual((device.enabled, device.failures), (0, push.MAX_FAILURES))
		self.assertEqual(self.send().status, "Skipped")

	def test_a_wrong_request_is_not_tried_again(self):
		self.send(rejected(400))
		self.assertEqual(len(self.calls), 1)

	def test_a_user_who_lost_the_role_has_no_devices(self):
		frappe.get_doc("User", NORTH_ONE).remove_roles("Sales One User")
		self.assertFalse(frappe.db.exists(push.DEVICE, {"user": NORTH_ONE}))

	def test_a_disabled_user_has_no_devices_and_gets_nothing(self):
		user = frappe.get_doc("User", NORTH_ONE)
		user.enabled = 0
		user.save(ignore_permissions=True)
		self.assertFalse(frappe.db.exists(push.DEVICE, {"user": NORTH_ONE}))
		self.assertEqual(self.send().status, "Skipped")

	def test_a_phone_belongs_to_who_signed_in_last(self):
		add_device(NORTH_TWO)
		self.assertEqual(frappe.db.get_value(push.DEVICE, self.device, "user"), NORTH_TWO)
		self.assertEqual(frappe.db.count(push.DEVICE, {"endpoint_hash": push._hash(ENDPOINT)}), 1)


class TestApi(NotificationCase):
	def setUp(self):
		super().setUp()
		self.lead = make_lead("Api One", owner=NORTH_ONE)
		notify.deliver("lead_assigned", LEAD, self.lead, NORTH_ONE)
		notify.deliver("lead_assigned", LEAD, make_lead("Api Two", owner=NORTH_TWO), NORTH_TWO)

	def test_a_user_sees_their_own_notifications_only(self):
		frappe.set_user(NORTH_ONE)
		found = api.get_notifications()
		self.assertEqual([row.reference_name for row in found["rows"]], [self.lead])
		self.assertEqual(found["unread"], 1)

	def test_marking_read_leaves_other_users_alone(self):
		frappe.set_user(NORTH_ONE)
		self.assertEqual(api.mark_read(), 0)
		self.assertEqual(notify.unread(NORTH_TWO), 1)

	def test_opening_the_record_marks_its_notification_read(self):
		frappe.set_user(NORTH_ONE)
		self.assertEqual(api.mark_read(doctype=LEAD, record=self.lead), 0)

	def test_only_the_listed_choices_are_saved(self):
		frappe.set_user(NORTH_ONE)
		saved = api.save_settings(new_message=False)
		self.assertEqual((saved.new_message, saved.lead_assigned, saved.phone_notifications), (0, 1, 0))
		self.assertEqual(notify.save_settings(NORTH_ONE, {"user": HEAD, "new_message": True}).new_message, 1)
		self.assertEqual(frappe.db.get_value(notify.SETTING, NORTH_ONE, "user"), NORTH_ONE)

	def test_a_user_without_sales_one_gets_nothing(self):
		frappe.get_doc("User", NORTH_ONE).remove_roles("Sales One User")
		scope.clear()
		frappe.set_user(NORTH_ONE)
		self.assertRaises(frappe.PermissionError, api.get_notifications)
		self.assertRaises(frappe.PermissionError, api.get_state)
