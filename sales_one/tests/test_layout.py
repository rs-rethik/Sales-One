import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from sales_one.api import attendance as attendance_api
from sales_one.api import customers as customers_api
from sales_one.api import me as me_api
from sales_one.api import pipeline as pipeline_api
from sales_one.api import search as search_api
from sales_one.sales_one.doctype.sales_check_in.test_sales_check_in import make_user
from sales_one.tests.test_today import make_deal, make_lead, make_task, start_day

REP = "sales.one.rep@example.com"
OTHER_REP = "sales.one.other@example.com"
MANAGER = "sales.one.manager@example.com"
LATE = "sales.one.late@example.com"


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
		make_user(LATE, "Sales One User", "Sales User")
		for user in (REP, OTHER_REP, MANAGER):
			start_day(user)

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

	def test_new_lead_number_finds_existing_records(self):
		lead = make_lead(REP, "Karthik Test")
		frappe.db.set_value("CRM Lead", lead, "mobile_no", "+91 98430 12345")
		frappe.set_user(REP)
		self.assertEqual([r["name"] for r in search_api.find_by_mobile("9843012345")], [lead])
		self.assertEqual(search_api.find_by_mobile("123"), [])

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
		self.assertEqual(me["attendance"]["state"], "on_duty")
		self.assertEqual(me["today"]["visits"], 0)

	def test_team_shows_status_and_a_rep_sees_only_themselves(self):
		make_task(REP, "Late task", add_days(nowdate(), -3))
		frappe.set_user(REP)
		self.assertEqual([r["user"] for r in me_api.get_team()["rows"]], [REP])
		frappe.set_user(MANAGER)
		rows = {r["user"]: r for r in me_api.get_team("today")["rows"]}
		self.assertEqual(
			(rows[REP]["state"], rows[REP]["work_mode"], rows[REP]["overdue"]), ("on_duty", "Office", 1)
		)
		self.assertEqual(rows[LATE]["state"], "not_started")
		self.assertNotIn(MANAGER, rows)

	def test_team_shows_where_and_when_they_checked_in_and_their_day(self):
		frappe.set_user(MANAGER)
		team = me_api.get_team("today")
		rows = {r["user"]: r for r in team["rows"]}
		self.assertEqual(
			(rows[REP]["check_in"]["latitude"], rows[REP]["check_in"]["longitude"]), (11.1, 77.3)
		)
		self.assertTrue(rows[REP]["first_in"])
		self.assertEqual(
			team["totals"]["not_started"], sum(1 for r in team["rows"] if r["state"] == "not_started")
		)

		# the day's log: the check-in with its place, then a status change
		frappe.set_user(REP)
		attendance_api.set_status("Field")
		frappe.set_user(MANAGER)
		day = me_api.get_team_day(REP)
		self.assertEqual([e["kind"] for e in day["events"]], ["in", "status"])
		self.assertEqual(day["events"][0]["place"]["latitude"], 11.1)
		self.assertEqual(day["events"][1]["work_mode"], "Field")

		# a rep sees only their own day
		frappe.set_user(REP)
		self.assertEqual(me_api.get_team_day(REP)["user"], REP)
		with self.assertRaises(frappe.PermissionError):
			me_api.get_team_day(OTHER_REP)

	def test_managers_can_start_their_day(self):
		frappe.set_user(MANAGER)
		self.assertEqual(attendance_api.get_status()["state"], "on_duty")

	def test_screens_wait_for_the_check_in(self):
		frappe.set_user(LATE)
		for call in (pipeline_api.get_deals, me_api.get_me, lambda: search_api.search_everything("x")):
			with (
				self.subTest(call=call),
				self.assertRaisesRegex(frappe.ValidationError, "Start your day first"),
			):
				call()

	def test_screens_close_when_the_day_ends_and_reopen_on_a_new_start(self):
		here = {"latitude": 11.1, "longitude": 77.3}
		frappe.set_user(REP)
		attendance_api.check_out(location=here, client_id="end-closes")
		for call in (pipeline_api.get_deals, me_api.get_me, lambda: attendance_api.set_status("Field")):
			with (
				self.subTest(call=call),
				self.assertRaisesRegex(frappe.ValidationError, "ended|Start your day"),
			):
				call()
		# ended by mistake: starting again opens the app
		attendance_api.check_in(location=here, client_id="start-again")
		self.assertEqual(attendance_api.get_status()["state"], "on_duty")
		self.assertEqual(me_api.get_me()["attendance"]["state"], "on_duty")
