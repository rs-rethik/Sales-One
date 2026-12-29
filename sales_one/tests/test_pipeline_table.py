"""The Pipeline's List and Report views and its filters."""

import json

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from sales_one import pipeline, team
from sales_one.activity import DEAL, LEAD
from sales_one.api import pipeline as api
from sales_one.tests.utils import make_user

OWNER = "so.table.one@example.com"
OTHER = "so.table.two@example.com"


class TestPipelineTable(FrappeTestCase):
	def setUp(self):
		for user in (OWNER, OTHER):
			make_user(user, "Sales One User", "Sales User")
		kinds = {s.type: s.name for s in reversed(pipeline.stages(DEAL))}
		self.open, self.won = kinds["Open"], kinds["Won"]
		self.second = [s.name for s in pipeline.stages(DEAL) if s.type in pipeline.OPEN_TYPES][1]
		self.small = self.deal("SO Table Small", 1000, self.open, nowdate())
		self.big = self.deal("SO Table Big", 90000, self.second, add_days(nowdate(), 400))
		self.bare = self.deal("SO Table Bare", 0, self.open, None)
		self.done = self.deal("SO Table Done", 500, self.won, nowdate())
		self.theirs = self.deal("SO Table Theirs", 7000, self.open, nowdate(), OTHER)
		frappe.set_user(OWNER)

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback()

	def deal(self, title, value, status, closing, owner=OWNER, **more):
		"""A row as Frappe CRM leaves it, without its save hooks."""
		doc = frappe.get_doc(
			{
				"doctype": DEAL,
				"name": frappe.generate_hash(length=10),
				"organization": title,
				"status": status,
				"deal_value": value,
				"deal_owner": owner,
				"expected_closure_date": closing,
				**more,
			}
		)
		doc.creation = doc.modified = frappe.utils.now()
		doc.owner = doc.modified_by = owner
		doc.db_insert()
		return doc.name

	def names(self, *filters, **options):
		answer = api.get_table(DEAL, filters=json.dumps(filters), **options)
		self.assertEqual(answer["count"], len(answer["rows"]))
		return [row.name for row in answer["rows"]]

	def test_list_has_only_records_the_user_reaches_with_true_totals(self):
		answer = api.get_table(DEAL)
		self.assertEqual({r.name for r in answer["rows"]}, {self.small, self.big, self.bare})
		self.assertEqual((answer["count"], answer["value"]), (3, 91000))
		self.assertEqual(self.names(view="won"), [self.done])
		# asking for the other person's deals by name doesn't widen the list
		self.assertEqual(self.names(["deal_owner", "is", OTHER]), [])
		self.assertRaises(frappe.PermissionError, api.get_table, DEAL, reach="team")

	def test_sorting_keeps_empty_values_last(self):
		by_date = dict(sort="expected_closure_date")
		self.assertEqual(self.names(descending=False, **by_date), [self.small, self.big, self.bare])
		self.assertEqual(self.names(descending=True, **by_date), [self.big, self.small, self.bare])
		self.assertRaises(frappe.ValidationError, api.get_table, DEAL, sort="name; drop")

	def test_filters(self):
		mine = {self.small, self.big, self.bare}
		cases = [
			(["status", "is", self.second], {self.big}),
			(["status", "is not", self.second], {self.small, self.bare}),
			(["status", "is", [self.open, self.second]], mine),
			(["status", "is not", [self.open, self.second]], set()),
			(["organization", "contains", "table b"], {self.big, self.bare}),
			(["deal_value", ">=", "1000"], {self.small, self.big}),
			(["deal_value", "<=", "1000"], {self.small, self.bare}),
			(["deal_value", "not set", ""], {self.bare}),
			(["expected_closure_date", "within", "today"], {self.small}),
			(["expected_closure_date", ">=", add_days(nowdate(), 1)], {self.big}),
			(["expected_closure_date", "not set", ""], {self.bare}),
			(["territory", "not set", ""], mine),
			# the whole of today, on a field that holds the time too
			(["creation", "<=", nowdate()], mine),
			(["creation", "within", "today"], mine),
		]
		for row, expected in cases:
			with self.subTest(filter=row):
				self.assertEqual(set(self.names(row)), expected)
		self.assertEqual(self.names(["deal_value", ">=", "1"], ["status", "is", self.open]), [self.small])

	def test_a_filter_that_does_not_fit_is_refused(self):
		for row in (
			["owner", "is", OTHER],
			["lost_notes", "contains", "x"],
			["status", ">=", "a"],
			["status", "is", ""],
			["status", "is", []],
			["status", "is", [["a"]]],
			["status", "is", ["a"] * 101],
			["creation", ">=", "not a date"],
			["creation", "within", "forever"],
			["status"],
			"status",
			[{"a": 1}, "is", "x"],
		):
			with self.subTest(filter=row):
				self.assertRaises(frappe.ValidationError, api.get_table, DEAL, filters=json.dumps([row]))
		self.assertRaises(frappe.ValidationError, api.get_table, "User")

	def test_board_takes_the_same_filters(self):
		filters = json.dumps([["deal_value", ">=", "1000"]])
		self.assertEqual(api.get_deals(filters=filters)["count"], 2)
		filters = json.dumps([["lead_name", "contains", "nobody has this name"]])
		self.assertEqual(api.get_leads(filters=filters)["count"], 0)

	def test_report_adds_up_the_list(self):
		report = api.get_report(DEAL)
		self.assertEqual(
			[(r.key, r["count"], r.value) for r in report["rows"]],
			[(self.open, 2, 1000), (self.second, 1, 90000)],
		)
		self.assertEqual((report["count"], report["value"]), (3, 91000))
		for doctype, groups in api.pipeline_table.GROUPS.items():
			for group in groups:
				with self.subTest(doctype=doctype, group=group):
					report = api.get_report(doctype, group_by=group)
					self.assertEqual(sum(r["count"] for r in report["rows"]), report["count"])
		months = [r.key for r in api.get_report(DEAL, group_by="expected_closure_date")["rows"]]
		self.assertEqual((months[0], months[-1]), (nowdate()[:7], ""))
		self.assertRaises(frappe.ValidationError, api.get_report, DEAL, group_by="name")

	def test_another_currency_counts_at_its_rate(self):
		dollars = self.deal("SO Table Dollars", 100, self.open, None, currency="USD", exchange_rate=90)
		answer = api.get_table(DEAL, sort="deal_value")
		self.assertEqual([r.name for r in answer["rows"]][:3], [self.big, dollars, self.small])
		self.assertEqual(answer["value"], 100000)
		self.assertEqual(api.get_report(DEAL)["rows"][0].value, 10000)
		board = api.get_deals()
		self.assertEqual((board["value"], board["columns"][0]["value"]), (100000, 10000))
		self.assertEqual(set(self.names(["deal_value", ">=", "5000"])), {self.big, dollars})
		self.assertEqual(team._deals_by_owner([OWNER], pipeline.OPEN_TYPES), {OWNER: (4, 100000)})

	def test_choices_come_from_the_users_own_records(self):
		fields = {f["field"]: f for f in api.get_filter_fields(DEAL)}
		self.assertEqual([o["value"] for o in fields["deal_owner"]["options"]], [OWNER])
		self.assertEqual({o["value"] for o in fields["status"]["options"]}, {self.open, self.second, self.won})
		self.assertTrue(api.get_filter_fields(LEAD))
