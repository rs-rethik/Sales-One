from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from sales_one import lead_origin
from sales_one.api import create as create_api
from sales_one.capture import CUSTOM_TEMPERATURE, set_temperature
from sales_one.create import EVENT_FIELD, EVENT_SOURCE
from sales_one.tests.test_layout import make_customer
from sales_one.tests.utils import make_deal, make_user

REP = "sales.one.create@example.com"
ITEM = "SO-CREATE-TEST-ITEM"


HSN = "60063200"


def make_item(code: str) -> str:
	# India Compliance wants an HSN code on every item
	if not frappe.db.exists("GST HSN Code", HSN):
		frappe.get_doc({"doctype": "GST HSN Code", "hsn_code": HSN}).insert(ignore_permissions=True)
	if not frappe.db.exists("Item", code):
		frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": code,
				"item_name": code,
				"item_group": frappe.db.get_value("Item Group", {"is_group": 0}),
				"stock_uom": "Nos",
				"is_stock_item": 0,
				"is_sales_item": 1,
				"gst_hsn_code": HSN,
			}
		).insert(ignore_permissions=True)
	return code


def deal_items(qty: float = 10, rate: float = 120) -> list[dict]:
	"""A new deal needs at least one product."""
	return [{"item_code": make_item(ITEM), "qty": qty, "rate": rate}]


def lead_origin_fields() -> list[str]:
	return [lead_origin.LATITUDE, lead_origin.LONGITUDE, lead_origin.ACCURACY, lead_origin.IP_ADDRESS]


class TestCreate(FrappeTestCase):
	def setUp(self):
		frappe.db.savepoint("create_test")
		make_user(REP, "Sales One User", "Sales User", "Employee")
		frappe.set_user(REP)

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="create_test")

	def test_lead_is_mine_and_a_number_on_an_open_lead_makes_another_lead(self):
		made = create_api.create_lead(
			{
				"lead_temperature": "Warm",
				"first_name": "Ravi Test",
				"mobile_no": "98765 40001",
				"organization": "Ravi Knits Test",
			}
		)
		lead = frappe.get_doc("CRM Lead", made["name"])
		self.assertEqual((lead.lead_owner, lead.first_name), (REP, "Ravi Test"))

		again = create_api.create_lead(
			{"lead_temperature": "Warm", "first_name": "Someone Else", "mobile_no": "+91 9876540001"}
		)
		# the client's choice (December 2026): an open lead with the number doesn't stop a new lead
		self.assertNotIn("existing", again)
		self.assertNotEqual(again["name"], lead.name)
		self.assertEqual(frappe.db.count("CRM Lead", {"first_name": "Someone Else"}), 1)

	def test_a_lead_keeps_where_it_was_made_and_saves_without_a_position(self):
		values = {"lead_temperature": "Warm", "first_name": "Origin Test", "mobile_no": "98765 40011"}
		spot = {"latitude": 11.0168445123, "longitude": 76.9558321, "accuracy": 18.4}
		frappe.local.request_ip = "203.0.113.7"
		self.addCleanup(setattr, frappe.local, "request_ip", None)
		made = create_api.create_lead({**values, "position": spot})
		self.assertEqual(
			frappe.db.get_value("CRM Lead", made["name"], lead_origin_fields()),
			(11.0168445, 76.9558321, 18, "203.0.113.7"),
		)
		# the phone gave no position, or one that is no place on Earth: the lead saves with the IP only
		for number, position in (("12", None), ("13", {"latitude": 191, "longitude": "x"}), ("14", "here")):
			made = create_api.create_lead({**values, "mobile_no": f"98765 400{number}", "position": position})
			self.assertEqual(
				frappe.db.get_value("CRM Lead", made["name"], lead_origin_fields()),
				(0.0, 0.0, 0, "203.0.113.7"),
			)

	def test_a_number_on_an_open_deal_makes_no_lead(self):
		deal = make_deal(REP, "Open Deal Number Test")
		contact = frappe.get_doc(
			{
				"doctype": "Contact",
				"first_name": "Deal Person",
				"phone_nos": [{"phone": "9876540002", "is_primary_mobile_no": 1}],
			}
		).insert(ignore_permissions=True)
		deal_doc = frappe.get_doc("CRM Deal", deal)
		deal_doc.append("contacts", {"contact": contact.name})
		deal_doc.save(ignore_permissions=True)
		made = create_api.create_lead(
			{"lead_temperature": "Warm", "first_name": "Deal Number Lead", "mobile_no": "98765 40002"}
		)
		self.assertEqual((made["existing"]["kind"], made["existing"]["name"]), ("deal", deal))
		self.assertEqual(frappe.db.count("CRM Lead", {"first_name": "Deal Number Lead"}), 0)

	def test_a_lead_met_at_an_event_names_the_event(self):
		frappe.set_user("Administrator")
		if not frappe.db.exists("CRM Lead Source", EVENT_SOURCE):
			frappe.get_doc({"doctype": "CRM Lead Source", "source_name": EVENT_SOURCE}).insert()
		frappe.db.set_single_value("Sales One Settings", "event_name", "FLEXTRA - SGMA DEC '26")
		frappe.set_user(REP)
		self.assertEqual(
			create_api.get_options()["event"], {"source": EVENT_SOURCE, "name": "FLEXTRA - SGMA DEC '26"}
		)

		def event_of(mobile, **values):
			made = create_api.create_lead(
				{"lead_temperature": "Warm", "first_name": "Event Test", "mobile_no": mobile, **values}
			)
			return frappe.db.get_value("CRM Lead", made["name"], EVENT_FIELD)

		self.assertEqual(event_of("98765 40201", source=EVENT_SOURCE), "FLEXTRA - SGMA DEC '26")
		# the name is locked: one sent with the form is ignored
		self.assertEqual(
			event_of("98765 40202", source=EVENT_SOURCE, event_name="Knit Show Test"),
			"FLEXTRA - SGMA DEC '26",
		)
		# another source names no event
		self.assertFalse(event_of("98765 40203"))

	def test_a_lead_keeps_its_visiting_card_photos(self):
		front, back = (
			frappe.get_doc(
				{"doctype": "File", "file_name": name, "content": b"\x89PNG fake", "is_private": 1}
			).insert()
			for name in ("card-front.png", "card-back.png")
		)
		made = create_api.create_lead(
			{
				"lead_temperature": "Warm",
				"first_name": "Card Test",
				"mobile_no": "98765 40301",
				"card_photos": [front.file_url, back.file_url],
			}
		)
		attached = frappe.get_all(
			"File",
			filters={"attached_to_doctype": "CRM Lead", "attached_to_name": made["name"]},
			pluck="name",
		)
		self.assertCountEqual(attached, [front.name, back.name])

	def test_someone_elses_photo_is_not_kept_on_a_lead(self):
		frappe.set_user("Administrator")
		theirs = frappe.get_doc(
			{"doctype": "File", "file_name": "theirs.png", "content": b"\x89PNG fake", "is_private": 1}
		).insert()
		frappe.set_user(REP)
		with self.assertRaisesRegex(frappe.ValidationError, "wasn't found among your uploads"):
			create_api.create_lead(
				{
					"lead_temperature": "Warm",
					"first_name": "Card Test",
					"mobile_no": "98765 40302",
					"card_photos": [theirs.file_url],
				}
			)

	def test_lead_keeps_the_products_at_the_rate_typed(self):
		frappe.set_user("Administrator")
		make_item(ITEM)
		price_list = (
			frappe.db.get_single_value("Selling Settings", "selling_price_list") or "Standard Selling"
		)
		frappe.get_doc(
			{"doctype": "Item Price", "item_code": ITEM, "price_list": price_list, "price_list_rate": 150}
		).insert()
		frappe.set_user(REP)

		made = create_api.create_lead(
			{
				"lead_temperature": "Warm",
				"first_name": "Products Test",
				"mobile_no": "98765 40031",
				# the salesperson's rate wins over the list's 150; amounts are before tax
				"items": [{"item_code": ITEM, "qty": 4, "rate": 140}],
			}
		)
		lead = frappe.get_doc("CRM Lead", made["name"])
		self.assertEqual(
			[(p.product_name, p.qty, p.rate, p.amount) for p in lead.products], [(ITEM, 4, 140, 560)]
		)
		self.assertEqual((lead.total, lead.net_total), (560, 560))

		with self.assertRaisesRegex(frappe.ValidationError, "type the rate"):
			create_api.create_lead(
				{
					"lead_temperature": "Warm",
					"first_name": "X",
					"mobile_no": "98765 40033",
					"items": [{"item_code": ITEM, "qty": 1}],
				}
			)
		with self.assertRaisesRegex(frappe.ValidationError, "wasn't found"):
			create_api.create_lead(
				{
					"lead_temperature": "Warm",
					"first_name": "X",
					"mobile_no": "98765 40032",
					"items": [{"item_code": "NO-SUCH-ITEM", "rate": 10}],
				}
			)

	def test_mobile_lookup_fills_from_the_customer_and_its_contact(self):
		frappe.set_user("Administrator")
		customer = make_customer("Lookup Mills Test")
		address = frappe.get_doc(
			{
				"doctype": "Address",
				"address_title": customer,
				"address_line1": "12 Avinashi Road",
				"city": "Coimbatore",
				"state": "Tamil Nadu",
				"country": "India",
				"links": [{"link_doctype": "Customer", "link_name": customer}],
			}
		).insert()
		frappe.db.set_value("Customer", customer, "customer_primary_address", address.name)
		frappe.get_doc(
			{
				"doctype": "Contact",
				"first_name": "Anand",
				"last_name": "R",
				"email_ids": [{"email_id": "anand@lookup.example", "is_primary": 1}],
				"phone_nos": [{"phone": "+91 98765 40021", "is_primary_mobile_no": 1}],
				"links": [{"link_doctype": "Customer", "link_name": customer}],
			}
		).insert()
		frappe.set_user(REP)

		found = create_api.lookup_mobile("98765-40021")
		self.assertIsNone(found["existing"])
		self.assertEqual(
			found["customers"],
			[
				{
					"customer": customer,
					"organization": customer,
					"first_name": "Anand R",
					"email": "anand@lookup.example",
					"city": "Coimbatore",
				}
			],
		)
		self.assertEqual(create_api.lookup_mobile("98765 40099"), {"existing": None, "customers": []})

	def test_lead_needs_a_temperature_and_keeps_the_job_title(self):
		with self.assertRaisesRegex(frappe.ValidationError, "lead temperature"):
			create_api.create_lead({"first_name": "Temp Test", "mobile_no": "98765 40101"})
		made = create_api.create_lead(
			{
				"first_name": "Temp Test",
				"mobile_no": "98765 40102",
				"lead_temperature": "Hot",
				"job_title": "Purchase Manager",
			}
		)
		self.assertEqual(
			frappe.db.get_value("CRM Lead", made["name"], ["lead_temperature", "job_title"]),
			("Hot", "Purchase Manager"),
		)
		# no job title typed: saved as N/A
		blank = create_api.create_lead(
			{"first_name": "Temp Test", "mobile_no": "98765 40103", "lead_temperature": "Cold"}
		)
		self.assertEqual(frappe.db.get_value("CRM Lead", blank["name"], "job_title"), "N/A")

	def test_temperature_also_fills_the_sites_own_lead_temperature(self):
		# Pranera's sites have a mandatory Custom Field for it; adding one here would commit (DDL)
		lead = frappe.new_doc("CRM Lead")
		has_field = lead.meta.has_field
		with patch.object(lead.meta, "has_field", lambda name: name == CUSTOM_TEMPERATURE or has_field(name)):
			set_temperature(lead, "Hot")
		self.assertEqual((lead.lead_temperature, lead.get(CUSTOM_TEMPERATURE)), ("Hot", "Hot"))

	def test_lead_needs_a_mobile_and_a_name(self):
		with self.assertRaisesRegex(frappe.ValidationError, "10-digit mobile"):
			create_api.create_lead(
				{"lead_temperature": "Warm", "first_name": "Ravi Test", "mobile_no": "12345"}
			)
		with self.assertRaisesRegex(frappe.ValidationError, "person's name"):
			create_api.create_lead({"lead_temperature": "Warm", "mobile_no": "98765 40002"})

	def test_follow_up_is_a_task_on_the_deal_for_me(self):
		frappe.set_user("Administrator")
		deal = make_deal(REP, "Follow Up Test")
		frappe.set_user(REP)
		made = create_api.create_follow_up(
			{
				"title": "Call about the 40s price",
				"due_date": add_days(nowdate(), 1),
				"reference_doctype": "CRM Deal",
				"reference_docname": deal,
			}
		)
		task = frappe.get_doc("CRM Task", made["name"])
		self.assertEqual((task.assigned_to, task.reference_docname, task.status), (REP, deal, "Todo"))
		with self.assertRaisesRegex(frappe.ValidationError, "deal or lead"):
			create_api.create_follow_up({"title": "Loose", "due_date": add_days(nowdate(), 1)})


class TestProductsWithCrmItemSync(FrappeTestCase):
	"""CRM's ERPNext link with product sync on refuses a CRM Product made directly; an item made
	before the link was on has none. A lead with that item still saves, and its CRM Product is made by
	CRM's own Item sync, linked to the item."""

	SETTINGS = "ERPNext CRM Settings"

	def setUp(self):
		if not frappe.db.exists("DocType", self.SETTINGS) or not frappe.get_meta("CRM Product").has_field(
			"erpnext_item_code"
		):
			self.skipTest("this CRM has no ERPNext Item sync")
		frappe.db.savepoint("crm_sync_test")
		make_user(REP, "Sales One User", "Sales User", "Employee")
		# the item first, with the link off: like an item older than the link, it has no CRM Product
		make_item(ITEM)
		frappe.db.delete("CRM Product", {"product_code": ITEM})
		for field, value in (("enabled", 1), ("is_erpnext_in_different_site", 0), ("sync_products", 1)):
			frappe.db.set_single_value(self.SETTINGS, field, value)
		frappe.clear_document_cache(self.SETTINGS, self.SETTINGS)

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="crm_sync_test")
		frappe.clear_document_cache(self.SETTINGS, self.SETTINGS)

	def test_a_lead_with_an_older_item_saves_and_links_its_product(self):
		frappe.set_user(REP)
		made = create_api.create_lead(
			{
				"lead_temperature": "Warm",
				"first_name": "Sync Test",
				"mobile_no": "98765 40091",
				"items": [{"item_code": ITEM, "qty": 2, "rate": 100}],
			}
		)
		lead = frappe.get_doc("CRM Lead", made["name"])
		product = lead.products[0].product_code
		self.assertEqual(frappe.db.get_value("CRM Product", product, "erpnext_item_code"), ITEM)
