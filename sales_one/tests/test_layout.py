import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from sales_one.api import customers as customers_api
from sales_one.api import me as me_api
from sales_one.api import pipeline as pipeline_api
from sales_one.api import search as search_api
from sales_one.record_files import _own as record_files
from sales_one.tests.test_today import make_deal, make_lead, make_task
from sales_one.tests.utils import make_user

REP = "sales.one.rep@example.com"
OTHER_REP = "sales.one.other@example.com"
MANAGER = "sales.one.manager@example.com"
NEW_REP = "sales.one.late@example.com"


def make_customer(name: str) -> str:
	if not frappe.db.exists("Customer", name):
		frappe.get_doc(
			{
				"doctype": "Customer",
				"customer_name": name,
				"customer_group": frappe.db.get_value("Customer Group", {"is_group": 0}),
				"territory": frappe.db.get_value("Territory", {"is_group": 0}),
			}
		).insert(ignore_permissions=True)
	return name


def make_invoice(name: str, customer: str, total: float, outstanding: float, posting, due):
	"""A bare submitted Sales Invoice row: the 360 view only reads totals and dates."""
	frappe.get_doc(
		{
			"doctype": "Sales Invoice",
			"name": name,
			"customer": customer,
			"docstatus": 1,
			"posting_date": posting,
			"due_date": due,
			"base_grand_total": total,
			"grand_total": total,
			"outstanding_amount": outstanding,
			"currency": "INR",
		}
	).db_insert()


class TestLayoutScreens(FrappeTestCase):
	def setUp(self):
		frappe.db.savepoint("layout_test")
		make_user(REP, "Sales One User", "Sales User")
		make_user(OTHER_REP, "Sales One User", "Sales User")
		make_user(MANAGER, "Sales One Manager", "Sales Manager", "Sales User")
		make_user(NEW_REP, "Sales One User", "Sales User")

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="layout_test")

	def test_pipeline_shows_my_deals_by_stage_and_a_manager_everyones(self):
		mine = make_deal(REP, "Velan Fabrics Test", value=680000)
		make_deal(OTHER_REP, "KPR Knits Test")
		make_deal(REP, "Won Test", status="Won")
		make_task(REP, "Send revised quote", add_days(nowdate(), -2), mine)

		frappe.set_user(REP)
		deals = pipeline_api.get_deals()
		rows = [r for c in deals["columns"] for r in c["rows"]]
		self.assertEqual([r.name for r in rows], [mine])
		self.assertEqual(rows[0].title, "Velan Fabrics Test")
		self.assertTrue(rows[0].next_due)
		self.assertNotIn("Won", [c["stage"] for c in deals["columns"]])
		self.assertEqual(
			[r.title for c in pipeline_api.get_deals("won")["columns"] for r in c["rows"]], ["Won Test"]
		)

		# a manager's Pipeline opens on their own deals too; everyone's are in the "All" list
		frappe.set_user(MANAGER)
		self.assertEqual([c["rows"] for c in pipeline_api.get_deals()["columns"] if c["rows"]], [])
		titles = {r.title for c in pipeline_api.get_deals(reach="team")["columns"] for r in c["rows"]}
		self.assertTrue({"Velan Fabrics Test", "KPR Knits Test"} <= titles)
		frappe.set_user(REP)
		with self.assertRaises(frappe.PermissionError):
			pipeline_api.get_deals(reach="unassigned")

	def test_leads_are_columns_per_status_and_searchable(self):
		make_lead(REP, "Karthik Test")
		make_lead(REP, "Ravi Test", status="Contacted")
		frappe.set_user(REP)
		leads = pipeline_api.get_leads()
		# every open status is a column (a lead can be dragged into an empty one); these two have leads
		self.assertEqual({c["stage"] for c in leads["columns"] if c["rows"]}, {"New", "Contacted"})
		self.assertTrue(all(c["type"] in ("Open", "Ongoing", "On Hold") for c in leads["columns"]))
		found = pipeline_api.get_leads(text="karthik")
		self.assertEqual([r.title for c in found["columns"] for r in c["rows"]], ["Karthik Test"])

	def test_a_lead_moves_to_another_status(self):
		lead = make_lead(REP, "Moving Lead Test")
		frappe.set_user(REP)
		pipeline_api.move_stage("CRM Lead", lead, "Contacted")
		self.assertEqual(frappe.db.get_value("CRM Lead", lead, "status"), "Contacted")

	def test_record_has_next_step_and_timeline(self):
		deal = make_deal(REP, "Velan Fabrics Test")
		make_task(REP, "Send revised quote", add_days(nowdate(), 1), deal)
		frappe.set_user(REP)
		record = pipeline_api.get_record("CRM Deal", deal)
		self.assertEqual(record["next_task"].title, "Send revised quote")
		self.assertIn("task", {item["kind"] for item in record["timeline"]})
		with self.assertRaisesRegex(frappe.ValidationError, "only deals and leads"):
			pipeline_api.get_record("User", "Administrator")

	def test_a_records_files_are_the_ones_the_user_may_see(self):
		deal = make_deal(REP, "Files Knits Test")
		other = make_deal(REP, "Other Files Knits Test")
		frappe.set_user(REP)
		# no file: no reading of the user's shares for every doctype, only the deal's lead and the look for a file
		with self.assertQueryCount(2):
			self.assertEqual(record_files("CRM Deal", deal), [])

		frappe.set_user("Administrator")
		names = {
			frappe.get_doc(
				{
					"doctype": "File",
					"file_name": f"{title}.txt",
					"content": title,
					"is_private": private,
					"attached_to_doctype": "CRM Deal",
					"attached_to_name": deal,
				}
			)
			.insert(ignore_permissions=True)
			.name
			for title, private in (("open-test", 0), ("private-test", 1))
		}
		frappe.set_user(REP)
		allowed = set(
			frappe.get_list(
				"File", filters={"attached_to_doctype": "CRM Deal", "attached_to_name": deal}, pluck="name"
			)
		)
		shown = {row["name"] for row in pipeline_api.get_record("CRM Deal", deal)["files"]}
		self.assertEqual(shown, allowed)
		self.assertTrue(shown and shown <= names)
		self.assertEqual(pipeline_api.get_record("CRM Deal", other)["files"], [])

	def test_reps_cannot_open_someone_elses_deal(self):
		theirs = make_deal(OTHER_REP, "KPR Knits Test")
		frappe.set_user(REP)
		with self.assertRaises(frappe.PermissionError):
			pipeline_api.get_record("CRM Deal", theirs)

	def test_lead_moves_and_a_lost_status_needs_a_reason(self):
		lead = make_lead(REP, "Stage Test")
		lost = frappe.get_all("CRM Lead Status", filters={"type": "Lost"}, pluck="name", limit=1)[0]
		if not frappe.db.exists("CRM Lost Reason", "Other"):
			frappe.get_doc({"doctype": "CRM Lost Reason", "lost_reason": "Other"}).insert()
		frappe.set_user(REP)
		pipeline_api.move_stage("CRM Lead", lead, "Contacted")
		self.assertEqual(frappe.db.get_value("CRM Lead", lead, "status"), "Contacted")
		with self.assertRaisesRegex(frappe.ValidationError, "Pick why it was lost"):
			pipeline_api.move_stage("CRM Lead", lead, lost)
		with self.assertRaisesRegex(frappe.ValidationError, "reason is Other"):
			pipeline_api.move_stage("CRM Lead", lead, lost, lost_reason="Other")
		pipeline_api.move_stage("CRM Lead", lead, lost, lost_reason="Other", lost_notes="Bought elsewhere")
		self.assertEqual(
			frappe.db.get_value("CRM Lead", lead, ["status", "lost_reason", "lost_notes"]),
			(lost, "Other", "Bought elsewhere"),
		)

	def test_reps_cannot_move_someone_elses_lead(self):
		theirs = make_lead(OTHER_REP, "Theirs Test")
		frappe.set_user(REP)
		with self.assertRaises(frappe.PermissionError):
			pipeline_api.move_stage("CRM Lead", theirs, "Contacted")

	def test_converting_a_lead_makes_one_deal(self):
		lead = make_lead(REP, "Convert Test")
		frappe.db.set_value("CRM Lead", lead, "organization", "Convert Knits Test")
		frappe.set_user(REP)
		deal = pipeline_api.convert_lead(lead)["name"]
		self.assertEqual(
			frappe.db.get_value("CRM Deal", deal, ["lead", "organization"]), (lead, "Convert Knits Test")
		)
		self.assertEqual(pipeline_api.convert_lead(lead)["name"], deal)
		self.assertEqual(pipeline_api.get_record("CRM Lead", lead)["deal"], deal)

	def test_a_converted_leads_open_follow_ups_move_to_its_deal(self):
		lead = make_lead(REP, "Follow Convert Test")

		def lead_task(title, status):
			return frappe.get_doc(
				{
					"doctype": "CRM Task",
					"title": title,
					"assigned_to": REP,
					"status": status,
					"due_date": add_days(nowdate(), 1),
					"reference_doctype": "CRM Lead",
					"reference_docname": lead,
				}
			).insert(ignore_permissions=True)

		open_task = lead_task("Call back Test", "Todo")
		done_task = lead_task("First call Test", "Done")
		frappe.set_user(REP)
		deal = pipeline_api.convert_lead(lead)["name"]
		self.assertEqual(
			frappe.db.get_value("CRM Task", open_task.name, ["reference_doctype", "reference_docname"]),
			("CRM Deal", deal),
		)
		# work already done stays in the lead's history
		self.assertEqual(frappe.db.get_value("CRM Task", done_task.name, "reference_docname"), lead)
		self.assertEqual(pipeline_api.get_record("CRM Deal", deal)["next_task"].name, open_task.name)

	def test_search_finds_deals_and_customers(self):
		make_deal(REP, "Zyqx Fabrics Test")
		make_customer("Zyqx Fabrics Test")
		frappe.set_user(REP)
		found = search_api.search_everything("zyqx")
		self.assertEqual([d.organization for d in found["deals"]], ["Zyqx Fabrics Test"])
		self.assertEqual([c.name for c in found["customers"]], ["Zyqx Fabrics Test"])

	def test_customer_360_shows_sales_dues_and_overdue_invoices(self):
		customer = make_customer("Sri Murugan Test")
		make_invoice(
			"SINV-SO-TEST-1", customer, 214500, 214500, add_days(nowdate(), -51), add_days(nowdate(), -21)
		)
		make_invoice("SINV-SO-TEST-2", customer, 100000, 0, add_days(nowdate(), -20), add_days(nowdate(), 10))
		frappe.set_user(REP)
		view = customers_api.get_customer(customer)
		self.assertEqual((view["outstanding"], view["overdue"]["count"]), (214500, 1))
		self.assertEqual(view["overdue"]["rows"][0].days_late, 21)
		self.assertGreaterEqual(view["sales_this_year"], 100000)

	def test_customer_list_shows_month_sales_overdue_and_filters(self):
		billed = make_customer("Qzv Billed Test")
		late = make_customer("Qzv Late Test")
		make_customer("Qzv Quiet Test")
		make_invoice("SINV-SO-TEST-3", billed, 50000, 50000, nowdate(), add_days(nowdate(), 30))
		make_invoice("SINV-SO-TEST-4", late, 80000, 30000, add_days(nowdate(), -70), add_days(nowdate(), -40))
		frappe.set_user(REP)

		def names(view):
			result = customers_api.search_customers(text="Qzv", view=view)
			return {row.name: (row.sales_this_month, row.overdue) for row in result["rows"]}, result["total"]

		rows, total = names("all")
		self.assertEqual(total, 3)
		self.assertEqual(rows[billed], (50000, 0))
		self.assertEqual(rows[late], (0, 30000))
		self.assertEqual(names("billed"), ({billed: (50000, 0)}, 1))
		self.assertEqual(names("overdue"), ({late: (0, 30000)}, 1))

	def test_me_has_today_numbers(self):
		frappe.set_user(REP)
		me = me_api.get_me()
		self.assertNotIn("attendance", me)
		self.assertEqual(me["today"]["visits"], 0)

	def test_team_shows_numbers_and_a_rep_sees_only_themselves(self):
		make_task(REP, "Late task", add_days(nowdate(), -3))
		frappe.set_user(REP)
		self.assertEqual([r["user"] for r in me_api.get_team()["rows"]], [REP])
		frappe.set_user(MANAGER)
		rows = {r["user"]: r for r in me_api.get_team("today")["rows"]}
		self.assertEqual(rows[REP]["overdue"], 1)
		self.assertIn(NEW_REP, rows)
		for gone in ("state", "work_mode", "check_in", "first_in"):
			self.assertNotIn(gone, rows[REP])
		self.assertNotIn(MANAGER, rows)

	def test_screens_open_without_a_check_in(self):
		frappe.set_user(NEW_REP)
		self.assertIn("columns", pipeline_api.get_deals())
		self.assertIn("today", me_api.get_me())
		search_api.search_everything("x")
