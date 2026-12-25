import json

import frappe
from frappe.tests.utils import FrappeTestCase

from sales_one import stock_share
from sales_one.api import stock as api
from sales_one.tests.test_stock import HSN, NO_STOCK, REP
from sales_one.tests.test_stock_board import FABRIC, make_fabric
from sales_one.tests.utils import make_user

LINES = json.dumps([[FABRIC, "TRUE NAVY"], [FABRIC, "FRENCH WINE"], ["SOTEST NO SUCH FABRIC", "RED"]])


class TestStockShare(FrappeTestCase):
	def setUp(self):
		meta = frappe.get_meta("Item")
		if not all(meta.has_field(f) for f in ("commercial_name", "color", "width")):
			self.skipTest("this site's Item has no commercial name, colour and width")
		frappe.db.savepoint("stock_share_test")
		if not frappe.db.exists("GST HSN Code", HSN):
			frappe.get_doc({"doctype": "GST HSN Code", "hsn_code": HSN}).insert(ignore_permissions=True)
		make_user(REP, "Sales One User", "Sales User")
		make_user(NO_STOCK, "Sales One User")
		make_fabric("TRUE NAVY", "68OW", 760)
		make_fabric("TRUE NAVY", "72OW", 550)
		make_fabric("FRENCH WINE", "68OW")

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="stock_share_test")

	def test_the_ticked_lines_come_back_with_todays_numbers(self):
		frappe.set_user(REP)
		rows = api.get_stock_list(LINES)
		# in the order ticked; the fabric that doesn't exist is left out
		self.assertEqual(
			[(row["colour"], row["available"], row["status"]) for row in rows],
			[("TRUE NAVY", 1310, "Available"), ("FRENCH WINE", 0, "Out")],
		)

	def test_a_share_is_logged_with_the_exact_quantities(self):
		frappe.set_user(REP)
		name = api.log_stock_share(LINES, "WhatsApp", "Text")

		frappe.set_user("Administrator")
		share = frappe.get_doc(stock_share.SHARE, name)
		self.assertEqual((share.user, share.channel, share.share_format), (REP, "WhatsApp", "Text"))
		self.assertEqual(
			[(line.fabric, line.colour, line.available) for line in share.lines],
			[(FABRIC, "TRUE NAVY", 1310), (FABRIC, "FRENCH WINE", 0)],
		)

	def test_a_share_needs_lines_and_a_known_channel(self):
		frappe.set_user(REP)
		self.assertRaises(frappe.ValidationError, api.log_stock_share, "[]", "WhatsApp", "Text")
		self.assertRaises(frappe.ValidationError, api.log_stock_share, LINES, "Fax", "Text")
		self.assertRaises(frappe.ValidationError, api.log_stock_share, LINES, "Email", "Video")

	def test_a_user_without_stock_access_is_refused(self):
		frappe.set_user(NO_STOCK)
		self.assertRaises(frappe.PermissionError, api.get_stock_list, LINES)
		self.assertRaises(frappe.PermissionError, api.log_stock_share, LINES, "WhatsApp", "Text")
