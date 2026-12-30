import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, get_datetime, nowdate

from sales_one import scope, task_list
from sales_one.api import today as api
from sales_one.tests.test_scope import HEAD, NORTH_HEAD, NORTH_ONE, NORTH_TWO, SOUTH_ONE, make_hierarchy
from sales_one.tests.test_today import make_deal, make_task

WORD = "Qztask"


class TestTaskList(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		frappe.db.savepoint("task_list_class")
		make_hierarchy()
		noon = get_datetime(f"{nowdate()} 12:00:00")
		deal = make_deal(NORTH_ONE, "Qzdeal Garments")
		for who, title, due, reference, status in (
			(NORTH_ONE, "late", add_days(noon, -2), deal, "Todo"),
			(NORTH_ONE, "now", noon, None, "Todo"),
			(NORTH_ONE, "midnight", get_datetime(nowdate()), None, "Todo"),
			(NORTH_ONE, "next", get_datetime(add_days(nowdate(), 1)), None, "Backlog"),
			(NORTH_ONE, "undated", None, None, "Todo"),
			(NORTH_ONE, "finished", noon, None, "Done"),
			(NORTH_ONE, "dropped", noon, None, "Canceled"),
			(NORTH_TWO, "two", add_days(noon, -1), None, "Todo"),
			(SOUTH_ONE, "south", add_days(noon, -1), None, "Todo"),
		):
			make_task(who, f"{WORD} {title}", due, reference, status)

	@classmethod
	def tearDownClass(cls):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="task_list_class")
		scope.clear()
		super().tearDownClass()

	def setUp(self):
		frappe.db.savepoint("task_list_test")

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="task_list_test")

	def titles(self, user: str, text: str = WORD, **asked):
		frappe.set_user(user)
		self.found = api.get_tasks(text=text, **asked)
		return [row.title.removeprefix(f"{WORD} ") for row in self.found["rows"]]

	def test_open_tasks_come_soonest_first_and_undated_last(self):
		self.assertEqual(self.titles(NORTH_ONE), ["late", "midnight", "now", "next", "undated"])
		self.assertEqual(
			self.found["counts"], {"open": 5, "overdue": 1, "today": 2, "upcoming": 2, "done": 1}
		)
		self.assertEqual([row.overdue for row in self.found["rows"]], [True, False, False, False, False])
		self.assertEqual(self.found["people"], [])

	def test_each_view_has_its_own(self):
		for view, titles in (
			("overdue", ["late"]),
			("today", ["midnight", "now"]),
			("upcoming", ["next", "undated"]),
			("done", ["finished"]),
		):
			self.assertEqual(self.titles(NORTH_ONE, view=view), titles)

	def test_a_salesperson_never_sees_a_teammates(self):
		self.assertNotIn("two", self.titles(NORTH_ONE, reach="team"))
		with self.assertRaises(frappe.PermissionError):
			self.titles(NORTH_ONE, reach="team", person=NORTH_TWO)

	def test_a_regional_manager_sees_their_team_but_cannot_change_it(self):
		self.assertEqual(self.titles(NORTH_HEAD), [])
		self.assertEqual(self.titles(NORTH_HEAD, reach="team", view="overdue"), ["late", "two"])
		self.assertFalse(any(row.can_change for row in self.found["rows"]))
		self.assertEqual(self.found["rows"][0].reference_title.lower(), "qzdeal garments")
		overdue = {person["name"]: person["overdue"] for person in self.found["people"]}
		self.assertEqual((overdue[NORTH_ONE], overdue[NORTH_TWO]), (1, 1))
		self.assertNotIn(SOUTH_ONE, overdue)
		self.assertEqual(self.titles(NORTH_HEAD, reach="team", person=NORTH_TWO), ["two"])
		with self.assertRaises(frappe.PermissionError):
			self.titles(NORTH_HEAD, reach="team", person=SOUTH_ONE)

	def test_a_manager_sees_everyone(self):
		self.assertEqual(self.titles(HEAD, reach="team", view="overdue"), ["late", "two", "south"])

	def test_whoever_is_offered_a_change_can_make_it(self):
		self.titles(NORTH_ONE)
		self.assertTrue(all(row.can_change for row in self.found["rows"]))
		for user, reach in ((NORTH_ONE, "mine"), (HEAD, "team")):
			self.titles(user, reach=reach)
			for row in self.found["rows"]:
				if row.can_change:
					api.move_task(row.name, add_days(nowdate(), 3))

	def test_home_opens_with_an_undated_task(self):
		frappe.set_user(NORTH_ONE)
		self.assertEqual([row.title for row in api.get_today()["overdue"]["rows"]], [f"{WORD} late"])
		api.move_overdue_to_tomorrow()
		self.assertEqual(self.titles(NORTH_ONE, view="upcoming"), ["next", "late", "undated"])

	def test_the_search_also_finds_the_deal(self):
		self.assertEqual(self.titles(NORTH_ONE, text="Qzdeal"), ["late"])
		self.assertEqual(self.titles(NORTH_TWO, text="Qzdeal"), [])

	def test_a_page_at_a_time(self):
		self.addCleanup(setattr, task_list, "PAGE", task_list.PAGE)
		task_list.PAGE = 2
		self.assertEqual(self.titles(NORTH_ONE), ["late", "midnight"])
		self.assertEqual(self.titles(NORTH_ONE, start=4), ["undated"])
		self.assertEqual(self.titles(NORTH_ONE, limit=3)[:2], ["late", "midnight"])
		self.assertEqual(len(self.found["rows"]), 3)
		self.assertEqual(self.found["counts"]["open"], 5)

	def test_only_its_own_views(self):
		for asked in ({"view": "all"}, {"reach": "everyone"}):
			with self.assertRaises(frappe.ValidationError):
				self.titles(NORTH_ONE, **asked)
