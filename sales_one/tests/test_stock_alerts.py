from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, now_datetime

from sales_one import notify, stock_alerts, stock_board
from sales_one.api import stock as api
from sales_one.tests.test_stock import HSN, NO_STOCK, REP, STORES, receive
from sales_one.tests.test_stock_board import FABRIC, make_fabric
from sales_one.tests.utils import make_user

OTHER_REP = "so-test-other-rep@example.com"
WINE = "FRENCH WINE"


class TestStockAlerts(FrappeTestCase):
	def setUp(self):
		meta = frappe.get_meta("Item")
		if not all(meta.has_field(f) for f in ("commercial_name", "color", "width")):
			self.skipTest("this site's Item has no commercial name, colour and width")
		frappe.db.savepoint("stock_alerts_test")
		if not frappe.db.exists("GST HSN Code", HSN):
			frappe.get_doc({"doctype": "GST HSN Code", "hsn_code": HSN}).insert(ignore_permissions=True)
		make_user(REP, "Sales One User", "Sales User")
		make_user(OTHER_REP, "Sales One User", "Sales User")
		make_user(NO_STOCK, "Sales One User")
		self.wine = make_fabric(WINE, "68OW")
		make_fabric("TRUE NAVY", "68OW", 760)

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="stock_alerts_test")

	def notes(self, user: str) -> list:
		return frappe.get_all(
			notify.NOTIFICATION,
			filters={"user": user, "kind": notify.BACK_IN_STOCK},
			fields=["title", "customer", "reference_name", "is_read"],
		)

	def test_a_user_starts_and_stops_waiting_on_a_colour(self):
		frappe.set_user(REP)
		self.assertFalse(api.get_stock_alert(FABRIC, WINE))
		self.assertTrue(api.set_stock_alert(FABRIC, True, WINE))
		# a second tap while waiting keeps the one alert
		self.assertTrue(api.set_stock_alert(FABRIC, True, WINE))
		self.assertTrue(api.get_stock_alert(FABRIC, WINE))
		self.assertEqual(frappe.db.count(stock_alerts.ALERT, {"user": REP, "status": "Watching"}), 1)

		self.assertFalse(api.set_stock_alert(FABRIC, False, WINE))
		self.assertFalse(api.get_stock_alert(FABRIC, WINE))
		self.assertEqual(frappe.db.count(stock_alerts.ALERT, {"user": REP, "status": "Cancelled"}), 1)

	def test_only_an_out_of_stock_line_the_user_can_see_is_watched(self):
		frappe.set_user(REP)
		self.assertRaises(frappe.ValidationError, api.set_stock_alert, FABRIC, True, "TRUE NAVY")
		self.assertRaises(frappe.ValidationError, api.set_stock_alert, "SOTEST NO SUCH FABRIC", True, "RED")

		frappe.set_user(NO_STOCK)
		self.assertRaises(frappe.PermissionError, api.set_stock_alert, FABRIC, True, WINE)
		self.assertRaises(frappe.PermissionError, api.get_stock_alert, FABRIC, WINE)

	def test_the_user_is_told_once_when_stock_comes_back(self):
		frappe.set_user(REP)
		api.set_stock_alert(FABRIC, True, WINE)
		frappe.set_user("Administrator")

		stock_alerts.check()
		self.assertEqual(self.notes(REP), [])

		receive(self.wine, 800, STORES)
		stock_alerts.check()
		notes = self.notes(REP)
		self.assertEqual(len(notes), 1)
		self.assertEqual(notes[0].customer, f"{FABRIC} · {WINE}")
		self.assertEqual(notes[0].title, "Back in stock. 800 Kg available.")
		alert = frappe.get_doc(stock_alerts.ALERT, notes[0].reference_name)
		self.assertEqual((alert.user, alert.status, alert.available), (REP, "Sent", 800))

		# sent once, then off: the next check tells nobody, and the user is no longer waiting
		stock_alerts.check()
		self.assertEqual(len(self.notes(REP)), 1)
		frappe.set_user(REP)
		self.assertFalse(api.get_stock_alert(FABRIC, WINE))

	def test_the_message_names_the_customer_of_the_users_open_enquiry(self):
		frappe.set_user(REP)
		api.set_stock_alert(FABRIC, True, WINE)
		enquiry = api.log_stock_enquiry(FABRIC, WINE, 500)
		frappe.set_user("Administrator")
		frappe.db.set_value(stock_alerts.ENQUIRY, enquiry, "customer_name", "Kavin Knits")

		receive(self.wine, 1275.5, STORES)
		stock_alerts.check()
		self.assertEqual(
			self.notes(REP)[0].title, "Back in stock. 1,275.5 Kg available. Kavin Knits asked for 500 Kg."
		)

	def test_a_cancelled_alert_or_another_users_alert_tells_nobody_else(self):
		frappe.set_user(REP)
		api.set_stock_alert(FABRIC, True, WINE)
		api.set_stock_alert(FABRIC, False, WINE)
		frappe.set_user(OTHER_REP)
		api.set_stock_alert(FABRIC, True, WINE)
		frappe.set_user("Administrator")

		receive(self.wine, 50, STORES)
		stock_alerts.check()
		self.assertEqual(self.notes(REP), [])
		self.assertEqual(len(self.notes(OTHER_REP)), 1)

	def test_the_notification_opens_the_stock_page_on_the_colour(self):
		frappe.set_user(REP)
		api.set_stock_alert(FABRIC, True, WINE)
		frappe.set_user("Administrator")
		receive(self.wine, 10, STORES)
		stock_alerts.check()

		row = notify.rows(REP)["rows"][0]
		self.assertEqual(row.kind, notify.BACK_IN_STOCK)
		self.assertEqual(row.url, "/sales/stock?q=SOTEST+MARS+200+FRENCH+WINE")

	def test_one_fabric_that_fails_leaves_the_others_to_be_told(self):
		other = "SOTEST VENUS 180"
		other_wine = make_fabric(WINE, "68OW", fabric=other)
		frappe.set_user(REP)
		api.set_stock_alert(FABRIC, True, WINE)
		api.set_stock_alert(other, True, WINE)
		frappe.set_user("Administrator")
		receive(self.wine, 20, STORES)
		receive(other_wine, 20, STORES)

		real = stock_board.rows_of

		def broken_for_mars(pairs):
			if pairs[0][0] == FABRIC:
				raise RuntimeError("stock read failed")
			return real(pairs)

		with patch.object(stock_board, "rows_of", broken_for_mars):
			stock_alerts.check()
		self.assertEqual([note.customer for note in self.notes(REP)], [f"{other} · {WINE}"])
		# the failed fabric is still waited on, and goes out on the next run
		frappe.set_user(REP)
		self.assertTrue(api.get_stock_alert(FABRIC, WINE))
		frappe.set_user("Administrator")
		stock_alerts.check()
		self.assertEqual(len(self.notes(REP)), 2)

	def test_old_sent_and_stopped_alerts_are_cleared_but_waiting_ones_stay(self):
		frappe.set_user(REP)
		api.set_stock_alert(FABRIC, True, WINE)
		api.set_stock_alert(FABRIC, False, WINE)
		api.set_stock_alert(FABRIC, True, WINE)
		frappe.set_user("Administrator")
		old = add_days(now_datetime(), -(stock_alerts.KEEP_DAYS + 1))
		frappe.db.set_value(stock_alerts.ALERT, {"user": REP}, "modified", old, update_modified=False)

		stock_alerts.delete_old()
		left = frappe.get_all(stock_alerts.ALERT, filters={"user": REP}, pluck="status")
		self.assertEqual(left, ["Watching"])

	def test_a_user_who_left_is_not_told_and_the_alert_switches_off(self):
		frappe.set_user(OTHER_REP)
		api.set_stock_alert(FABRIC, True, WINE)
		frappe.set_user("Administrator")
		frappe.db.set_value("User", OTHER_REP, "enabled", 0)

		receive(self.wine, 30, STORES)
		stock_alerts.check()
		self.assertEqual(self.notes(OTHER_REP), [])
		self.assertEqual(frappe.db.get_value(stock_alerts.ALERT, {"user": OTHER_REP}, "status"), "Sent")

	def test_a_user_waits_on_a_limited_number_of_colours(self):
		make_fabric("PLUM", "68OW")
		frappe.set_user(REP)
		with patch.object(stock_alerts, "MAX_WATCHING", 1):
			api.set_stock_alert(FABRIC, True, WINE)
			self.assertRaises(frappe.ValidationError, api.set_stock_alert, FABRIC, True, "PLUM")
			# stopping one frees a place
			api.set_stock_alert(FABRIC, False, WINE)
			self.assertTrue(api.set_stock_alert(FABRIC, True, "PLUM"))
