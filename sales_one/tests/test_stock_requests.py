import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from sales_one import stock_requests
from sales_one.api import stock as api
from sales_one.tests.test_stock import HSN, NO_STOCK, REP
from sales_one.tests.test_stock_board import BUYER, FABRIC, make_fabric, order
from sales_one.tests.utils import make_user

OTHER_REP = "so-test-other-rep@example.com"


class TestStockRequests(FrappeTestCase):
	def setUp(self):
		meta = frappe.get_meta("Item")
		if not all(meta.has_field(f) for f in ("commercial_name", "color", "width")):
			self.skipTest("this site's Item has no commercial name, colour and width")
		frappe.db.savepoint("stock_requests_test")
		if not frappe.db.exists("GST HSN Code", HSN):
			frappe.get_doc({"doctype": "GST HSN Code", "hsn_code": HSN}).insert(ignore_permissions=True)
		make_user(REP, "Sales One User", "Sales User")
		make_user(OTHER_REP, "Sales One User", "Sales User")
		make_user(NO_STOCK, "Sales One User")
		make_fabric("TRUE NAVY", "68OW", 760)
		# the order makes the test customer
		order(make_fabric("FRENCH WINE", "68OW"))

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="stock_requests_test")

	def test_an_enquiry_keeps_what_was_asked_and_what_was_available(self):
		frappe.set_user(REP)
		name = api.log_stock_enquiry(FABRIC, "FRENCH WINE", 500, needed_by=add_days(nowdate(), 7))

		frappe.set_user("Administrator")
		enquiry = frappe.get_doc(stock_requests.ENQUIRY, name)
		self.assertEqual(
			(enquiry.user, enquiry.fabric, enquiry.colour, enquiry.quantity, enquiry.available),
			(REP, FABRIC, "FRENCH WINE", 500, 0),
		)
		self.assertEqual((enquiry.status, enquiry.uom, enquiry.customer), ("Open", "Kg", None))

	def test_an_enquiry_needs_a_quantity_a_known_line_and_a_date_from_today(self):
		frappe.set_user(REP)
		self.assertRaises(frappe.ValidationError, api.log_stock_enquiry, FABRIC, "FRENCH WINE", 0)
		self.assertRaises(frappe.ValidationError, api.log_stock_enquiry, "SOTEST NO SUCH FABRIC", "RED", 5)
		self.assertRaises(
			frappe.ValidationError,
			api.log_stock_enquiry,
			FABRIC,
			"TRUE NAVY",
			5,
			needed_by=add_days(nowdate(), -1),
		)

	def test_a_made_to_order_request_needs_a_customer(self):
		frappe.set_user(REP)
		self.assertRaises(frappe.ValidationError, api.request_stock_mto, FABRIC, "TRUE NAVY", 500, "")
		name = api.request_stock_mto(FABRIC, "TRUE NAVY", 500, BUYER, note=" same shade as 3 Nov ")

		frappe.set_user("Administrator")
		request = frappe.get_doc(stock_requests.MTO, name)
		self.assertEqual(
			(request.status, request.customer, request.quantity, request.available, request.note),
			("Requested", BUYER, 500, 760, "same shade as 3 Nov"),
		)

	def test_a_user_sees_and_closes_only_their_own(self):
		frappe.set_user(REP)
		name = api.log_stock_enquiry(FABRIC, "FRENCH WINE", 500)
		api.request_stock_mto(FABRIC, "TRUE NAVY", 500, BUYER)
		mine = api.get_stock_requests()
		self.assertEqual([row.name for row in mine["enquiries"]], [name])
		self.assertEqual(len(mine["mto"]), 1)

		frappe.set_user(OTHER_REP)
		theirs = api.get_stock_requests()
		self.assertEqual((theirs["enquiries"], theirs["mto"]), ([], []))
		self.assertRaises(frappe.PermissionError, api.close_stock_enquiry, name, "Supplied")

		frappe.set_user("Administrator")
		self.assertEqual(frappe.db.get_value(stock_requests.ENQUIRY, name, "status"), "Open")

	def test_a_lost_enquiry_needs_a_reason(self):
		frappe.set_user(REP)
		name = api.log_stock_enquiry(FABRIC, "FRENCH WINE", 500)
		self.assertRaises(frappe.ValidationError, api.close_stock_enquiry, name, "Lost")
		self.assertRaises(frappe.ValidationError, api.close_stock_enquiry, name, "Lost", "Bad mood")
		self.assertRaises(frappe.ValidationError, api.close_stock_enquiry, name, "Open")
		api.close_stock_enquiry(name, "Lost", "Delivery time")

		frappe.set_user("Administrator")
		enquiry = frappe.get_doc(stock_requests.ENQUIRY, name)
		self.assertEqual((enquiry.status, enquiry.lost_reason), ("Lost", "Delivery time"))
		self.assertTrue(enquiry.closed_on)

	def test_a_closed_enquiry_stays_closed(self):
		frappe.set_user(REP)
		name = api.log_stock_enquiry(FABRIC, "FRENCH WINE", 500)
		api.close_stock_enquiry(name, "Supplied")
		self.assertRaises(frappe.ValidationError, api.close_stock_enquiry, name, "Lost", "Price")

		frappe.set_user("Administrator")
		self.assertEqual(frappe.db.get_value(stock_requests.ENQUIRY, name, "status"), "Supplied")

	def test_a_quantity_must_be_a_finite_number(self):
		frappe.set_user(REP)
		for bad in (float("nan"), float("inf"), -5):
			self.assertRaises(frappe.ValidationError, api.log_stock_enquiry, FABRIC, "FRENCH WINE", bad)

	def test_a_user_without_stock_access_is_refused(self):
		frappe.set_user(NO_STOCK)
		self.assertRaises(frappe.PermissionError, api.log_stock_enquiry, FABRIC, "TRUE NAVY", 5)
		self.assertRaises(frappe.PermissionError, api.request_stock_mto, FABRIC, "TRUE NAVY", 5, BUYER)
		self.assertRaises(frappe.PermissionError, api.get_stock_requests)
		self.assertRaises(frappe.PermissionError, api.close_stock_enquiry, "any enquiry", "Supplied")
