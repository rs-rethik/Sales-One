import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, get_datetime, getdate, now_datetime, nowdate

from sales_one import scope
from sales_one.api import pipeline as pipeline_api
from sales_one.api import today as api
from sales_one.tests.test_scope import (
	HEAD,
	NORTH_HEAD,
	NORTH_ONE,
	NORTH_TWO,
	SOUTH_ONE,
	make_hierarchy,
)
from sales_one.tests.utils import make_user

REP = "sales.one.rep@example.com"
OTHER_REP = "sales.one.other@example.com"
NO_CRM = "sales.one.nocrm@example.com"


def make_deal(owner: str, organization: str, status: str = "Qualification", value: float = 100000) -> str:
	lost = {"lost_reason": "Poor Fit"} if status == "Lost" else {}
	if not frappe.db.exists("CRM Organization", organization):
		frappe.get_doc({"doctype": "CRM Organization", "organization_name": organization}).insert(
			ignore_permissions=True
		)
	deal = frappe.get_doc(
		{
			"doctype": "CRM Deal",
			"organization": organization,
			"deal_owner": owner,
			"status": status,
			"deal_value": value,
			**lost,
		}
	).insert(ignore_permissions=True)
	return deal.name


def make_task(assigned_to: str, title: str, due, deal: str | None = None, status: str = "Todo") -> int:
	task = frappe.get_doc(
		{
			"doctype": "CRM Task",
			"title": title,
			"assigned_to": assigned_to,
			"status": status,
			"due_date": due,
			"reference_doctype": "CRM Deal" if deal else None,
			"reference_docname": deal,
		}
	).insert(ignore_permissions=True)
	return task.name  # CRM Task names are numbers


def age(doctype: str, name: str, days: int):
	"""Make a record look untouched (and created) `days` ago."""
	then = add_days(now_datetime(), -days)
	frappe.db.set_value(doctype, name, {"modified": then, "creation": then}, update_modified=False)


def make_lead(owner: str, first_name: str, status: str = "New") -> str:
	lead = frappe.get_doc(
		{"doctype": "CRM Lead", "first_name": first_name, "lead_owner": owner, "status": status}
	).insert(ignore_permissions=True)
	return lead.name


def add_note(doctype: str, name: str):
	frappe.get_doc(
		{"doctype": "FCRM Note", "title": "Called", "reference_doctype": doctype, "reference_docname": name}
	).insert(ignore_permissions=True)


def set_no_action_days(leads: int = 0, deals: int = 0):
	settings = frappe.get_doc("Sales One Settings")
	settings.update({"lead_no_action_days": leads, "deal_no_action_days": deals})
	settings.save(ignore_permissions=True)


def make_sales_order(name: str, day, items: list[tuple[str, float]], docstatus: int = 1):
	"""A bare submitted Sales Order row for the top-items query (no ERPNext validation needed for a read)."""
	order = frappe.get_doc(
		{"doctype": "Sales Order", "name": name, "docstatus": docstatus, "transaction_date": day}
	)
	order.db_insert()
	for idx, (code, qty) in enumerate(items, start=1):
		frappe.get_doc(
			{
				"doctype": "Sales Order Item",
				"name": f"{name}-{idx}",
				"parent": name,
				"parenttype": "Sales Order",
				"parentfield": "items",
				"idx": idx,
				"item_code": code,
				"item_name": code.replace("-", " "),
				"stock_qty": qty,
				"docstatus": docstatus,
			}
		).db_insert()


class TestTasksBadge(FrappeTestCase):
	def test_counts_my_open_tasks_due_today_and_overdue(self):
		frappe.db.savepoint("tasks_badge_test")
		self.addCleanup(frappe.db.rollback, save_point="tasks_badge_test")
		self.addCleanup(frappe.set_user, "Administrator")
		make_user(REP, "Sales One User", "Sales User")
		make_user(OTHER_REP, "Sales One User", "Sales User")
		noon = f"{nowdate()} 12:00:00"
		frappe.set_user(REP)
		before = pipeline_api.get_counts()["tasks"]
		frappe.set_user("Administrator")
		make_task(REP, "Today", noon)
		make_task(REP, "Overdue", add_days(noon, -3))
		make_task(REP, "Later", add_days(noon, 3))
		make_task(REP, "Finished", noon, status="Done")
		make_task(OTHER_REP, "Someone else's", noon)
		frappe.set_user(REP)
		self.assertEqual(pipeline_api.get_counts()["tasks"] - before, 2)


class TestToday(FrappeTestCase):
	def setUp(self):
		frappe.db.savepoint("today_test")
		make_user(REP, "Sales One User", "Sales User")
		make_user(OTHER_REP, "Sales One User", "Sales User")
		make_user(NO_CRM, "Sales One User")
		self.today_noon = get_datetime(f"{nowdate()} 12:00:00")

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="today_test")

	def test_tasks_today_and_overdue_are_my_open_tasks(self):
		deal = make_deal(REP, "Velan Fabrics Test")
		overdue = make_task(REP, "Send revised quote", add_days(self.today_noon, -2), deal)
		due_today = make_task(REP, "Call back about 40s price", self.today_noon)
		make_task(REP, "Next week", add_days(self.today_noon, 7))
		make_task(REP, "Already done", self.today_noon, status="Done")
		make_task(OTHER_REP, "Someone else's", self.today_noon)

		frappe.set_user(REP)
		today = api.get_today()

		self.assertEqual([r.name for r in today["tasks_today"]["rows"]], [due_today])
		self.assertEqual([r.name for r in today["overdue"]["rows"]], [overdue])
		self.assertEqual(today["overdue"]["rows"][0].reference_title, "Velan Fabrics Test")

	def test_new_leads_are_untouched_open_leads(self):
		waiting = make_lead(REP, "Karthik")
		called = make_lead(REP, "Ravi")
		add_note("CRM Lead", called)
		make_lead(REP, "Already contacted", status="Contacted")
		make_lead(OTHER_REP, "Not mine")

		frappe.set_user(REP)
		self.assertEqual([r["name"] for r in api.get_today()["new_leads"]["rows"]], [waiting])

	def test_no_action_uses_the_days_in_settings(self):
		quiet_lead = make_lead(REP, "Quiet", status="Contacted")
		busy_lead = make_lead(REP, "Busy", status="Contacted")
		quiet_deal = make_deal(REP, "Mg Apparels Test")
		won = make_deal(REP, "Sri Murugan Test", status="Won")
		for doctype, name in (
			("CRM Lead", quiet_lead),
			("CRM Lead", busy_lead),
			("CRM Deal", quiet_deal),
			("CRM Deal", won),
		):
			age(doctype, name, 5)
		add_note("CRM Lead", busy_lead)

		frappe.set_user(REP)
		today = api.get_today()
		self.assertEqual([r["name"] for r in today["idle_leads"]["rows"]], [quiet_lead])
		self.assertEqual([r["name"] for r in today["idle_deals"]["rows"]], [quiet_deal])
		self.assertEqual((today["idle_leads"]["days"], today["idle_leads"]["rows"][0]["idle_days"]), (3, 5))

		frappe.set_user("Administrator")
		set_no_action_days(leads=7, deals=10)
		frappe.set_user(REP)
		today = api.get_today()
		self.assertEqual((today["idle_leads"]["rows"], today["idle_deals"]["rows"]), ([], []))
		self.assertEqual((today["idle_leads"]["days"], today["idle_deals"]["days"]), (7, 10))

	def test_deals_past_closing_show_once(self):
		late = make_deal(REP, "Arun Garments Test")
		frappe.db.set_value(
			"CRM Deal", late, "expected_closure_date", add_days(nowdate(), -3), update_modified=False
		)
		age("CRM Deal", late, 9)

		frappe.set_user(REP)
		today = api.get_today()
		self.assertEqual([r["name"] for r in today["past_closing"]["rows"]], [late])
		self.assertEqual(today["idle_deals"]["rows"], [])

	def test_top_items_are_the_most_ordered_of_the_last_week(self):
		make_sales_order("SO-TEST-1", nowdate(), [("Yarn-30s", 500), ("Yarn-40s", 100)])
		make_sales_order("SO-TEST-2", add_days(nowdate(), -6), [("Yarn-40s", 900)])
		make_sales_order("SO-TEST-3", add_days(nowdate(), -8), [("Yarn-Old", 9999)])
		make_sales_order("SO-TEST-4", nowdate(), [("Yarn-Draft", 9999)], docstatus=0)

		frappe.set_user(REP)
		rows = api.get_today()["top_items"]["rows"]
		codes = [r.item_code for r in rows]
		self.assertEqual(codes[:2], ["Yarn-40s", "Yarn-30s"])
		self.assertNotIn("Yarn-Old", codes)
		self.assertNotIn("Yarn-Draft", codes)

	def test_move_overdue_to_tomorrow_keeps_the_time(self):
		late = make_task(REP, "Send sample swatches", add_days(self.today_noon, -2))
		due_today = make_task(REP, "Call about the quote", self.today_noon)
		frappe.set_user(REP)

		result = api.move_overdue_to_tomorrow()
		moved = get_datetime(frappe.db.get_value("CRM Task", late, "due_date"))
		self.assertEqual((moved.date(), moved.hour), (add_days(getdate(), 1), 12))
		self.assertEqual(
			get_datetime(frappe.db.get_value("CRM Task", due_today, "due_date")), self.today_noon
		)
		self.assertEqual(result["overdue"]["total"], 0)

	def test_complete_and_move_a_task(self):
		task = make_task(REP, "Send revised quote", add_days(self.today_noon, -1))
		frappe.set_user(REP)

		api.move_task(task, str(add_days(getdate(), 3)))
		self.assertEqual(getdate(frappe.db.get_value("CRM Task", task, "due_date")), add_days(getdate(), 3))
		self.assertEqual(get_datetime(frappe.db.get_value("CRM Task", task, "due_date")).hour, 12)

		api.complete_task(task)
		self.assertEqual(frappe.db.get_value("CRM Task", task, "status"), "Done")

	def test_task_cannot_move_to_the_past(self):
		task = make_task(REP, "Send revised quote", self.today_noon)
		frappe.set_user(REP)
		with self.assertRaisesRegex(frappe.ValidationError, "today or a later day"):
			api.move_task(task, str(add_days(getdate(), -1)))

	def test_reps_cannot_change_someone_elses_task(self):
		task = make_task(OTHER_REP, "Theirs", self.today_noon)
		frappe.set_user(REP)
		with self.assertRaisesRegex(frappe.ValidationError, "only they or a manager"):
			api.complete_task(task)

	def test_a_user_who_loses_the_role_is_refused_on_the_next_call(self):
		"""The Sales One roles carry their own CRM rights, so the role alone is enough; taking it away
		stops the user at once, in the middle of a started day."""
		task = make_task(NO_CRM, "Mine", self.today_noon)
		frappe.set_user(NO_CRM)
		api.get_today()
		frappe.set_user("Administrator")
		frappe.get_doc("User", NO_CRM).remove_roles("Sales One User")
		frappe.set_user(NO_CRM)
		with self.assertRaises(frappe.PermissionError):
			api.complete_task(task)
		with self.assertRaises(frappe.PermissionError):
			api.get_today()

	def test_quick_view_shows_a_deal_with_its_open_tasks(self):
		deal = make_deal(REP, "Velan Fabrics Test")
		make_task(REP, "Send revised quote", self.today_noon, deal)
		frappe.set_user(REP)

		record = api.get_record("CRM Deal", deal)

		self.assertEqual((record["title"], record["status"]), ("Velan Fabrics Test", "Qualification"))
		self.assertEqual([t.title for t in record["tasks"]], ["Send revised quote"])

	def test_today_opens_without_a_check_in(self):
		frappe.set_user(OTHER_REP)
		self.assertIn("tasks_today", api.get_today())

	def test_quick_view_refuses_other_doctypes(self):
		frappe.set_user(REP)
		with self.assertRaisesRegex(frappe.ValidationError, "only deals and leads"):
			api.get_record("User", "Administrator")


class TestHomeFigures(FrappeTestCase):
	"""The three numbers on Home: a salesperson's own, a regional manager's team's, a manager's all."""

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		make_hierarchy()

	@classmethod
	def tearDownClass(cls):
		super().tearDownClass()
		scope.clear()

	def setUp(self):
		frappe.db.savepoint("home_figures_test")
		self.noon = get_datetime(f"{nowdate()} 12:00:00")

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="home_figures_test")

	def figures(self, user: str) -> dict:
		frappe.set_user(user)
		try:
			return api.get_today()["figures"]
		finally:
			frappe.set_user("Administrator")

	def added(self, user: str, make) -> tuple:
		"""How much each number grew for the user: a manager's also count what the site already has."""
		keys = ("leads", "follow_ups", "tasks")
		before = self.figures(user)
		make()
		after = self.figures(user)
		return tuple(after[key] - before[key] for key in keys)

	def make_day(self):
		"""One open lead, one overdue and two of today's tasks north; a lead and a late task south."""
		make_lead(NORTH_ONE, "North")
		converted = make_lead(NORTH_ONE, "A deal now")
		frappe.db.set_value("CRM Lead", converted, "converted", 1)
		make_task(NORTH_ONE, "Late", add_days(self.noon, -2))
		make_task(NORTH_ONE, "Today", self.noon)
		make_task(NORTH_TWO, "Today too", self.noon)
		make_task(NORTH_ONE, "Next week", add_days(self.noon, 7))
		make_task(NORTH_ONE, "Done", self.noon, status="Done")
		make_lead(SOUTH_ONE, "South")
		make_task(SOUTH_ONE, "South late", add_days(self.noon, -1))

	def test_a_salesperson_sees_their_own(self):
		self.make_day()
		self.assertEqual(self.figures(NORTH_ONE), {"reach": "me", "leads": 1, "follow_ups": 1, "tasks": 1})

	def test_a_regional_manager_sees_the_team(self):
		self.make_day()
		make_task(NORTH_HEAD, "The head's own", self.noon)
		self.assertEqual(self.figures(NORTH_HEAD), {"reach": "team", "leads": 1, "follow_ups": 1, "tasks": 3})

	def test_a_manager_sees_everyone_and_themselves(self):
		def day_with_their_own():
			self.make_day()
			make_task(HEAD, "The manager's own", self.noon)

		self.assertEqual(self.added(HEAD, day_with_their_own), (2, 2, 3))
		self.assertEqual(self.figures(HEAD)["reach"], "all")

	def test_a_user_who_left_is_not_counted(self):
		self.make_day()
		frappe.db.set_value("User", NORTH_TWO, "enabled", 0)
		self.assertEqual(self.figures(NORTH_HEAD)["tasks"], 1)

	def test_open_leads_match_the_list_they_open(self):
		self.make_day()
		for user, reach in ((NORTH_ONE, "mine"), (NORTH_HEAD, "team"), (HEAD, "team")):
			leads = self.figures(user)["leads"]
			frappe.set_user(user)
			self.assertEqual(pipeline_api.get_leads(reach=reach)["count"], leads, user)
			frappe.set_user("Administrator")

	def test_the_numbers_follow_a_task_that_is_done_or_moved(self):
		late = make_task(NORTH_ONE, "Late", add_days(self.noon, -2))
		due = make_task(NORTH_ONE, "Today", self.noon)
		frappe.set_user(NORTH_ONE)
		self.assertEqual(api.move_task(late, nowdate())["figures"]["follow_ups"], 0)
		self.assertEqual(api.complete_task(due)["figures"]["tasks"], 1)
		self.assertEqual(api.move_overdue_to_tomorrow()["figures"]["tasks"], 1)
