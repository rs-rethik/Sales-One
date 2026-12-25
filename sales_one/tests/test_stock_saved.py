import frappe
from frappe.tests.utils import FrappeTestCase

from sales_one import stock_saved
from sales_one.api import stock as api
from sales_one.tests.test_stock import HSN, NO_STOCK, REP
from sales_one.tests.test_stock_board import FABRIC, make_fabric
from sales_one.tests.utils import make_user

OTHER_REP = "so-test-stock-rep-2@example.com"


class TestStockSaved(FrappeTestCase):
	def setUp(self):
		meta = frappe.get_meta("Item")
		if not all(meta.has_field(f) for f in ("commercial_name", "color", "width")):
			self.skipTest("this site's Item has no commercial name, colour and width")
		frappe.db.savepoint("stock_saved_test")
		if not frappe.db.exists("GST HSN Code", HSN):
			frappe.get_doc({"doctype": "GST HSN Code", "hsn_code": HSN}).insert(ignore_permissions=True)
		make_user(REP, "Sales One User", "Sales User")
		make_user(OTHER_REP, "Sales One User", "Sales User")
		make_user(NO_STOCK, "Sales One User")
		# the log of the site's real users doesn't rank these rows
		frappe.db.delete(stock_saved.SEARCH)
		stock_saved._frequent_pairs.clear_cache()

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="stock_saved_test")
		stock_saved._frequent_pairs.clear_cache()

	def test_a_favourite_is_the_users_own_and_shows_todays_numbers(self):
		make_fabric("TRUE NAVY", "68OW", 760)
		make_fabric("TRUE NAVY", "72OW", 550)

		frappe.set_user(REP)
		self.assertEqual(api.set_stock_favourite(FABRIC, "TRUE NAVY", True), [[FABRIC, "TRUE NAVY"]])
		# starred twice: still one
		api.set_stock_favourite(FABRIC, "true navy", True)
		saved = api.get_saved_stock()
		self.assertEqual(saved["starred"], [[FABRIC, "TRUE NAVY"]])
		row = saved["favourites"][0]
		self.assertEqual((row["fabric"], row["colour"], row["available"]), (FABRIC, "TRUE NAVY", 1310))

		frappe.set_user(OTHER_REP)
		self.assertEqual(api.get_saved_stock()["favourites"], [])
		# taking a star off only touches the user's own
		api.set_stock_favourite(FABRIC, "TRUE NAVY", False)

		frappe.set_user(REP)
		self.assertEqual(len(api.get_saved_stock()["favourites"]), 1)
		self.assertEqual(api.set_stock_favourite(FABRIC, "TRUE NAVY", False), [])

	def test_favourites_stop_at_the_limit(self):
		frappe.set_user(REP)
		for n in range(stock_saved.MAX_FAVOURITES):
			api.set_stock_favourite(FABRIC, f"COLOUR {n}", True)
		with self.assertRaises(frappe.ValidationError):
			api.set_stock_favourite(FABRIC, "ONE MORE", True)

	def test_the_rows_opened_most_are_frequently_searched(self):
		make_fabric("TRUE NAVY", "68OW", 760)
		make_fabric("BLACK", "68OW", 100)

		frappe.set_user(REP)
		api.log_stock_search(text="sotest mars", found=1)
		api.log_stock_search(text="sotest mars", fabric=FABRIC, colour="BLACK")
		frappe.set_user(OTHER_REP)
		for _ in range(2):
			api.log_stock_search(text="navy", fabric=FABRIC, colour="TRUE NAVY")
		# a row whose items are gone is left out
		api.log_stock_search(fabric="SOTEST NO SUCH FABRIC", colour="RED")

		frequent = api.get_saved_stock()["frequent"]
		self.assertEqual([row["colour"] for row in frequent], ["TRUE NAVY", "BLACK"])
		self.assertEqual(frequent[0]["available"], 760)
		# a search that opened no row is logged with what it found
		frappe.set_user("Administrator")
		search = frappe.get_all(
			stock_saved.SEARCH, filters={"fabric": ["is", "not set"]}, fields=["user", "search_text", "found"]
		)
		self.assertEqual([(s.user, s.search_text, s.found) for s in search], [(REP, "sotest mars", 1)])

	def test_a_user_without_stock_access_is_refused(self):
		frappe.set_user(NO_STOCK)
		self.assertRaises(frappe.PermissionError, api.get_saved_stock)
		self.assertRaises(frappe.PermissionError, api.set_stock_favourite, FABRIC, "BLACK", True)
		self.assertRaises(frappe.PermissionError, api.log_stock_search, "mars")
		frappe.set_user("Administrator")
		self.assertFalse(frappe.db.count(stock_saved.SEARCH))
