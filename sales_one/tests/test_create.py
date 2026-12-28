from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from sales_one import deal_form, documents, lead_origin
from sales_one.api import create as create_api
from sales_one.capture import CUSTOM_TEMPERATURE, set_temperature
from sales_one.create import EVENT_FIELD, EVENT_SOURCE
from sales_one.tests.test_layout import make_customer
from sales_one.tests.test_today import make_deal
from sales_one.tests.utils import make_user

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

	def test_deal_with_a_new_organisation_starts_at_the_first_stage(self):
		made = create_api.create_deal(
			{
				"organization_name": "Zeta Prints Test",
				"first_name": "Zeta",
				"mobile_no": "98765 40003",
				"expected_deal_value": "250000",
				"expected_closure_date": add_days(nowdate(), 20),
				"items": deal_items(),
			}
		)
		deal = frappe.get_doc("CRM Deal", made["name"])
		first = frappe.get_all(
			"CRM Deal Status", filters={"type": "Open"}, pluck="name", order_by="position asc", limit=1
		)
		self.assertEqual(
			(deal.organization, deal.deal_owner, deal.status), ("Zeta Prints Test", REP, first[0])
		)
		self.assertEqual(deal.expected_deal_value, 250000)
		self.assertEqual(len(deal.contacts), 1)

	def test_deal_for_a_known_organisation_uses_the_picked_contact(self):
		frappe.set_user("Administrator")
		org = frappe.get_doc(
			{"doctype": "CRM Organization", "organization_name": "Kappa Knits Test", "website": "kappa.test"}
		).insert()
		person = frappe.get_doc(
			{"doctype": "Contact", "first_name": "Kavin", "company_name": org.name, "email_ids": []}
		)
		person.append("phone_nos", {"phone": "98765 40011", "is_primary_mobile_no": 1})
		person.insert()
		frappe.set_user(REP)

		page = create_api.get_organization(org.name)
		self.assertEqual(page["website"], "kappa.test")
		self.assertEqual([c.name for c in page["contacts"]], [person.name])
		self.assertEqual([c.name for c in create_api.search_contacts("40011")], [person.name])

		made = create_api.create_deal(
			{"organization": org.name, "contact": person.name, "items": deal_items()}
		)
		deal = frappe.get_doc("CRM Deal", made["name"])
		self.assertEqual((deal.organization, deal.contacts[0].contact), (org.name, person.name))

	def test_deal_with_a_new_organisation_keeps_its_details_and_needs_a_contact(self):
		values = {
			"organization_name": "Lambda Looms Test",
			"website": "lambda.test",
			"no_of_employees": "11-50",
			"annual_revenue": "5000000",
			"items": deal_items(),
		}
		with self.assertRaisesRegex(frappe.ValidationError, "Pick the contact"):
			create_api.create_deal(values)
		with self.assertRaisesRegex(frappe.ValidationError, "number of employees"):
			create_api.create_deal({**values, "first_name": "Lata", "no_of_employees": "lots"})
		create_api.create_deal(
			{**values, "first_name": "Lata", "last_name": "M", "email": "lata@lambdaprints.in"}
		)
		org = frappe.get_doc("CRM Organization", "Lambda Looms Test")
		self.assertEqual(
			(org.website, org.no_of_employees, org.annual_revenue), ("lambda.test", "11-50", 5000000)
		)
		contact = frappe.get_doc("Contact", {"email_id": "lata@lambdaprints.in"})
		self.assertEqual((contact.first_name, contact.last_name), ("Lata", "M"))

	def test_deal_closing_date_cannot_be_in_the_past(self):
		with self.assertRaisesRegex(frappe.ValidationError, "can't be in the past"):
			create_api.create_deal(
				{
					"organization_name": "Late Test",
					"expected_closure_date": add_days(nowdate(), -1),
					"items": deal_items(),
				}
			)

	def test_deal_needs_a_product_and_keeps_them_with_its_source(self):
		values = {"organization_name": "Mu Mills Test", "first_name": "Mani"}
		with self.assertRaisesRegex(frappe.ValidationError, "at least one product"):
			create_api.create_deal(values)
		with self.assertRaisesRegex(frappe.ValidationError, "type the rate"):
			create_api.create_deal({**values, "items": [{"item_code": make_item(ITEM), "qty": 5}]})
		source = frappe.db.get_value("CRM Lead Source", {}) or (
			frappe.get_doc({"doctype": "CRM Lead Source", "source_name": "Deal Form Test"})
			.insert(ignore_permissions=True)
			.name
		)
		made = create_api.create_deal({**values, "source": source, "items": deal_items(10, 120)})
		deal = frappe.get_doc("CRM Deal", made["name"])
		self.assertEqual(deal.source, source)
		self.assertEqual([(row.product_name, row.qty, row.rate) for row in deal.products], [(ITEM, 10, 120)])
		# no expected value typed: the products' total before tax
		self.assertEqual(deal.expected_deal_value, 1200)

	def test_deal_for_an_existing_customer_keeps_it(self):
		if not deal_form.can_pick_customer():
			self.skipTest("This site's deals can't keep a customer (no Pranera CRM)")
		customer = make_customer("Nu Knits Customer Test")
		made = create_api.create_deal(
			{
				"organization_name": "Nu Knits Test",
				"first_name": "Nila",
				"customer": customer,
				"items": deal_items(),
			}
		)
		deal = frappe.get_doc("CRM Deal", made["name"])
		if deal.meta.has_field(deal_form.CUSTOMER_FIELD):
			self.assertEqual(deal.get(deal_form.CUSTOMER_FIELD), customer)
		with self.assertRaisesRegex(frappe.ValidationError, "wasn't found"):
			create_api.create_deal(
				{
					"organization_name": "Nu Knits Test",
					"first_name": "Nila",
					"customer": "No Such Customer Test",
					"items": deal_items(),
				}
			)

	def test_quotation_is_submitted_with_my_rate(self):
		customer = make_customer("Quote Create Test")
		make_item(ITEM)
		made = create_api.create_quotation(
			{
				"party": {"doctype": "Customer", "name": customer},
				"valid_till": add_days(nowdate(), 15),
				"items": [{"item_code": ITEM, "qty": 10, "rate": 120}],
			}
		)
		quotation = frappe.get_doc("Quotation", made["name"])
		self.assertEqual((quotation.docstatus, quotation.party_name), (1, customer))
		self.assertEqual((quotation.items[0].qty, quotation.items[0].rate), (10, 120))

	def test_sales_order_is_a_draft_or_submitted(self):
		customer = make_customer("Order Create Test")
		make_item(ITEM)
		values = {
			"party": {"doctype": "Customer", "name": customer},
			"delivery_date": add_days(nowdate(), 7),
			"items": [{"item_code": ITEM, "qty": 5, "rate": 90}],
		}
		draft = create_api.create_sales_order(values)
		submitted = create_api.create_sales_order({**values, "submit": 1})
		self.assertEqual((draft["docstatus"], submitted["docstatus"]), (0, 1))
		order = frappe.get_doc("Sales Order", submitted["name"])
		self.assertEqual((order.customer, order.items[0].qty, order.items[0].rate), (customer, 5, 90))
		with self.assertRaisesRegex(frappe.ValidationError, "delivery date"):
			create_api.create_sales_order({**values, "delivery_date": None})

	def test_order_against_a_quotation_links_back_to_it_and_its_deal(self):
		frappe.set_user("Administrator")
		deal = make_deal(REP, "Quote Order Mills Test")
		make_customer("Quote Order Mills Test")
		make_item(ITEM)
		frappe.set_user(REP)
		quote = create_api.create_quotation(
			{
				"party": {"doctype": "CRM Deal", "name": deal},
				"valid_till": add_days(nowdate(), 10),
				"items": [{"item_code": ITEM, "qty": 10, "rate": 120}],
			}
		)
		line = frappe.get_doc("Quotation", quote["name"]).items[0].name
		order = {"quotation": quote["name"], "delivery_date": add_days(nowdate(), 7), "submit": 1}

		with self.assertRaisesRegex(frappe.ValidationError, "only 10"):
			create_api.create_sales_order({**order, "items": [{"quotation_item": line, "qty": 11}]})
		first = create_api.create_sales_order({**order, "items": [{"quotation_item": line, "qty": 4}]})

		made = frappe.get_doc("Sales Order", first["name"])
		self.assertEqual(
			(made.items[0].prevdoc_docname, made.items[0].qty, made.items[0].rate),
			(quote["name"], 4, 120),
		)
		if documents.deal_field("Sales Order"):
			self.assertEqual(made.custom_crm_deal, deal)
		page = create_api.get_document("Quotation", quote["name"])
		self.assertEqual(page["status"], "Partially Ordered")
		self.assertEqual(page["lines"][0]["left_to_order"], 6)
		self.assertIn(("Sales Order", first["name"]), [(l["doctype"], l["name"]) for l in page["links"]])
		self.assertIn(("CRM Deal", deal), [(l["doctype"], l["name"]) for l in page["links"]])

		create_api.create_sales_order({**order, "items": [{"quotation_item": line, "qty": 6}]})
		page = create_api.get_document("Quotation", quote["name"])
		self.assertEqual(page["status"], "Ordered")
		self.assertIn("already ordered", page["order_block"])
		order_page = create_api.get_document("Sales Order", first["name"])
		self.assertIn(("Quotation", quote["name"]), [(l["doctype"], l["name"]) for l in order_page["links"]])

	def test_print_formats_list_the_usual_one_first_and_leave_out_disabled_ones(self):
		def add_format(name: str, disabled: int = 0):
			frappe.get_doc(
				{
					"doctype": "Print Format",
					"name": name,
					"doc_type": "Quotation",
					"print_format_type": "Jinja",
					"custom_format": 1,
					"html": "<p>{{ doc.name }}</p>",
					"disabled": disabled,
				}
			).insert(ignore_permissions=True)

		frappe.set_user("Administrator")
		for name, disabled in (("SO Test A", 0), ("SO Test B", 0), ("SO Test Off", 1)):
			add_format(name, disabled)
		quotation = frappe.new_doc("Quotation")
		with patch.object(quotation.meta, "default_print_format", "SO Test B", create=True):
			formats = documents.printing(quotation)["formats"]
			self.assertEqual(formats[0], "SO Test B")
			self.assertIn("SO Test A", formats)
			self.assertNotIn("SO Test Off", formats)
			self.assertEqual(len(formats), len(set(formats)))
		with patch.object(quotation.meta, "default_print_format", "SO Test Off", create=True):
			self.assertEqual(documents.printing(quotation)["formats"][0], "Standard")

	def test_a_draft_or_a_reader_without_print_permission_is_told_why(self):
		frappe.set_user("Administrator")
		quotation = frappe.new_doc("Quotation")
		for allowed in (0, 1):
			settings = frappe._dict(allow_print_for_draft=allowed, with_letterhead=1)
			with patch("frappe.get_cached_doc", return_value=settings):
				self.assertEqual(bool(documents.printing(quotation)["blocked"]), not allowed)
		with patch.object(type(quotation), "has_permission", return_value=False):
			self.assertIn("permission", documents.printing(quotation)["blocked"])

	def test_deal_quote_uses_its_customer_once_the_office_enables_it(self):
		frappe.set_user("Administrator")
		deal = make_deal(REP, "Waiting Mills Test")
		customer = make_customer("Waiting Mills Test")
		frappe.db.set_value("Customer", customer, "disabled", 1)
		make_item(ITEM)
		frappe.set_user(REP)
		values = {"party": {"doctype": "CRM Deal", "name": deal}, "items": [{"item_code": ITEM, "qty": 2}]}
		with self.assertRaisesRegex(frappe.ValidationError, "waiting for the office"):
			create_api.create_quotation(values)

		frappe.set_user("Administrator")
		frappe.db.set_value("Customer", customer, "disabled", 0)
		frappe.set_user(REP)
		made = create_api.create_quotation(values)
		self.assertEqual(frappe.db.get_value("Quotation", made["name"], "party_name"), customer)

	def test_quotation_rejects_a_zero_quantity(self):
		customer = make_customer("Quote Create Test")
		with self.assertRaisesRegex(frappe.ValidationError, "quantity above 0"):
			create_api.create_quotation(
				{
					"party": {"doctype": "Customer", "name": customer},
					"items": [{"item_code": make_item(ITEM), "qty": 0}],
				}
			)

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

	def test_expense_needs_an_employee(self):
		if "hrms" not in frappe.get_installed_apps():
			self.skipTest("HRMS isn't installed")
		# ERPNext takes the Employee role away from a user with no Employee record, so the right to
		# make a claim comes from HR User here
		frappe.set_user("Administrator")
		make_user(REP, "HR User")
		frappe.set_user(REP)
		with self.assertRaisesRegex(frappe.ValidationError, "isn't linked to an active Employee"):
			create_api.create_expense(
				{"bills": [{"expense_type": frappe.db.get_value("Expense Claim Type", {}), "amount": "450"}]}
			)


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
