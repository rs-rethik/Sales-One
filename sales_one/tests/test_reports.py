"""Reports: the recipe, what the user may see in it, saving, Excel and Jarvis's part."""

import io
import json
from unittest.mock import patch

import frappe
import openpyxl
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from sales_one import jarvis_chat, pipeline, report_jarvis
from sales_one.activity import DEAL
from sales_one.api import reports as api
from sales_one.report_recipe import Recipe, timespan
from sales_one.tests.utils import make_user

OWNER = "so.report.one@example.com"
OTHER = "so.report.two@example.com"
NO_ROLE = "so.report.none@example.com"
OURS = ["organization", "contains", "SO Report"]


def row(doctype: str, **values) -> str:
	"""A row as it is stored, without the doctype's own checks."""
	doc = frappe.get_doc({"doctype": doctype, "name": frappe.generate_hash(length=10), **values})
	doc.creation = doc.modified = values.get("creation") or frappe.utils.now()
	doc.db_insert()
	return doc.name


class TestReports(FrappeTestCase):
	def setUp(self):
		frappe.db.savepoint("reports_test")
		for user in (OWNER, OTHER):
			make_user(user, "Sales One User", "Sales User")
		make_user(NO_ROLE)
		self.status = pipeline.stages(DEAL)[0].name
		self.north = self.organization("SO Report North")
		self.south = self.organization("SO Report South")
		self.one = self.deal(self.north, 1000, lines=[("Navy", 10, 100), ("White", 5, 50)])
		self.two = self.deal(self.north, 3000, lines=[("Navy", 20, 200)])
		self.three = self.deal(self.south, 500, currency="USD", exchange_rate=80)
		self.theirs = self.deal(self.south, 70000, owner=OTHER, lines=[("Navy", 900, 9000)])
		frappe.set_user(OWNER)

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="reports_test")

	def organization(self, name: str) -> str:
		return row("CRM Organization", organization_name=name, name=name)

	def deal(self, organization, value, owner=OWNER, lines=(), **more) -> str:
		name = row(
			DEAL,
			organization=organization,
			deal_value=value,
			deal_owner=owner,
			owner=owner,
			status=self.status,
			expected_closure_date=nowdate(),
			**more,
		)
		for place, (product, qty, amount) in enumerate(lines, 1):
			row(
				"CRM Products",
				parent=name,
				parenttype=DEAL,
				parentfield="products",
				idx=place,
				product_name=product,
				qty=qty,
				amount=amount,
			)
		return name

	def recipe(self, *columns, filters=(), **more) -> dict:
		doctype = more.pop("doctype", DEAL)
		ours = [OURS] if doctype == DEAL else []
		return {"doctype": doctype, "columns": list(columns), "filters": [*ours, *filters], **more}

	def run_report(self, *columns, **more) -> dict:
		return api.run(json.dumps(self.recipe(*columns, **more)))

	def table(self, *columns, **more) -> list:
		answer = self.run_report(*columns, **more)
		return [[r[c["field"]] for c in answer["columns"]] for r in answer["rows"]]

	def refused(self, *columns, error=frappe.ValidationError, **more):
		with self.assertRaises(error):
			self.run_report(*columns, **more)

	# --- figures --------------------------------------------------------------------------------

	def test_a_list_has_the_users_records_and_its_totals(self):
		answer = self.run_report("organization", "deal_value", sort={"column": 1, "descending": 1})
		# 500 dollars at 80 are 40,000 rupees
		self.assertEqual([r["c1"] for r in answer["rows"]], [40000, 3000, 1000])
		self.assertEqual([r["record"] for r in answer["rows"]], [self.three, self.two, self.one])
		self.assertEqual((answer["count"], answer["totals"]["c1"]), (3, 44000))

	def test_a_total_adds_up_by_the_other_columns(self):
		columns = ("organization", "count()", "sum(deal_value)", "avg(deal_value)")
		answer = self.run_report(*columns, sort={"column": 2, "descending": 0})
		rows = [[r[f"c{n}"] for n in range(4)] for r in answer["rows"]]
		self.assertEqual(rows, [[self.north, 2, 4000, 2000], [self.south, 1, 40000, 40000]])
		totals = answer["totals"]
		self.assertEqual((answer["count"], totals["c1"], totals["c2"]), (2, 3, 44000))
		# the true average of the three deals, not of the two rows
		self.assertAlmostEqual(totals["c3"], 44000 / 3, places=2)

	def test_lines_and_formulas(self):
		rows = self.table(
			"products.product_name",
			"sum(products.qty)",
			"sum(products.amount) / sum(products.qty)",
			"count()",
			filters=[["products.qty", ">", 0]],
			sort={"column": 1, "descending": 1},
		)
		self.assertEqual(rows, [["Navy", 30, 10, 2], ["White", 5, 10, 1]])
		self.assertEqual(self.table("-deal_value * 2", filters=[["name", "is", self.one]]), [[-2000]])

	def test_figures_that_would_be_counted_twice_are_refused(self):
		self.refused("products.product_name", "sum(deal_value)")
		self.refused("sum(deal_value)", "sum(products.qty)")
		self.refused("sum(organization.annual_revenue)")
		# a list with its lines still shows the deal's value, without a total
		answer = self.run_report("deal_value", "products.qty")
		self.assertEqual((answer["totals"]["c0"], answer["totals"]["c1"]), (None, 35))

	def test_a_filter_on_lines_the_report_does_not_show_keeps_each_deal_once(self):
		found = self.run_report("sum(deal_value)", "count()", filters=[["products.qty", ">", 1]])
		self.assertEqual((found["rows"][0]["c0"], found["rows"][0]["c1"]), (4000, 2))
		rows = self.table(
			"name", filters=[["products.product_name", "is", "White"], ["products.qty", ">", 6]]
		)
		self.assertEqual(rows, [])

	def test_a_filter_on_a_total(self):
		answer = self.run_report(
			"organization", "sum(deal_value)", filters=[["sum(deal_value)", ">=", 10000]]
		)
		self.assertEqual((answer["count"], answer["totals"]["c1"]), (1, 40000))
		self.assertEqual(answer["rows"][0]["c0"], self.south)
		self.refused("organization", filters=[["sum(deal_value)", ">=", 1]])

	def test_dates_periods_and_me(self):
		month = nowdate()[:7]
		self.assertEqual(
			self.table({"value": "expected_closure_date", "by": "month"}, "count()"), [[month, 3]]
		)
		year, number = nowdate()[:4], (int(nowdate()[5:7]) + 2) // 3
		self.assertEqual(
			self.table({"value": "creation", "by": "quarter"}, "count()"), [[f"{year}-Q{number}", 3]]
		)
		for span in ("today", "this financial year", "last 7 days"):
			self.assertEqual(self.table("count()", filters=[["creation", "within", span]]), [[3]], span)
		self.assertEqual(
			self.table("count()", filters=[["expected_closure_date", "<=", add_days(nowdate(), -1)]]), [[0]]
		)
		self.assertEqual(self.table("count()", filters=[["deal_owner", "is", "me"]]), [[3]])
		# a person is shown by name
		self.assertEqual(self.table("deal_owner", "count()"), [["so.report.one", 3]])
		self.assertRaises(
			frappe.ValidationError, Recipe, self.recipe("name", filters=[["name", "within", "today"]])
		)

	def test_the_financial_year_is_april_to_march(self):
		for day, first, last in (("2027-02-10", "2026", "2027"), ("2027-04-01", "2027", "2028")):
			with patch("sales_one.report_recipe.nowdate", return_value=day):
				self.assertEqual(
					[str(d) for d in timespan("this financial year")], [f"{first}-04-01", f"{last}-03-31"]
				)

	def test_pages_have_every_row_once(self):
		with patch("sales_one.report_run.PAGE", 2):
			names = []
			for start in (0, 2):
				answer = api.run(json.dumps(self.recipe("status", sort={"column": 0})), start)
				names += [r["record"] for r in answer["rows"]]
		self.assertEqual(sorted(names), sorted([self.one, self.two, self.three]))

	# --- what the user may see ------------------------------------------------------------------

	def test_another_persons_records_are_in_no_row_total_filter_or_choice(self):
		for columns in (("name", "deal_value"), ("organization", "sum(deal_value)", "count()")):
			self.assertNotIn("70000", json.dumps(self.run_report(*columns), default=str))
		self.assertEqual(self.table("name", filters=[["name", "is", self.theirs]]), [])
		self.assertEqual(self.table("max(products.qty)"), [[20]])
		owners = [choice["value"] for choice in api.get_choices(DEAL, "deal_owner")]
		self.assertIn(OWNER, owners)
		self.assertNotIn(OTHER, owners)

	def test_a_linked_record_the_user_cannot_open_stays_empty(self):
		lead = row("CRM Lead", first_name="SO Secret", lead_name="SO Secret", lead_owner=OTHER, status="New")
		mine = row("CRM Lead", first_name="SO Mine", lead_name="SO Mine", lead_owner=OWNER, status="New")
		frappe.db.set_value(DEAL, self.one, "lead", lead)
		frappe.db.set_value(DEAL, self.two, "lead", mine)
		names = {r[0]: r[1] for r in self.table("name", "lead.lead_name")}
		self.assertEqual((names[self.one], names[self.two]), (None, "SO Mine"))
		self.assertEqual(self.table("name", filters=[["lead.lead_name", "contains", "Secret"]]), [])

	def test_records_and_fields_without_access_are_refused(self):
		denied = frappe.PermissionError
		self.refused("name", doctype="Salary Slip", error=denied)
		self.refused("name", doctype="User")
		self.refused("name", doctype="CRM Products")
		self.refused("name", doctype="No Such Thing")
		self.refused("deal_owner.api_key")
		self.refused("no_such_field")
		self.assertNotIn("Salary Slip", [d["value"] for d in api.get_doctypes()])
		meta = frappe.get_meta(DEAL)
		with patch.object(meta.get_field("deal_value"), "permlevel", 3):
			frappe.local.role_permissions = {}
			for used in (
				self.recipe("deal_value"),
				self.recipe("sum(deal_value)"),
				self.recipe("name", filters=[["deal_value", ">", 1]]),
			):
				self.assertRaises(frappe.ValidationError, api.run, json.dumps(used))
			self.assertNotIn("deal_value", [f["value"] for f in api.get_fields(DEAL)])

	def test_user_permissions_hold_for_other_records(self):
		allowed = row("Territory", name="SO 100% North", territory_name="SO 100% North", lft=9001, rgt=9002)
		for name, territory in (("SO Cust A", allowed), ("SO Cust B", None)):
			row("Customer", name=name, customer_name=name, territory=territory)
		ask = dict(doctype="Customer", filters=[["name", "contains", "SO Cust"]])
		self.assertEqual(len(self.table("name", **ask)), 2)
		frappe.set_user("Administrator")
		frappe.db.set_single_value("System Settings", "apply_strict_user_permissions", 1)
		frappe.get_doc(
			{"doctype": "User Permission", "user": OWNER, "allow": "Territory", "for_value": allowed}
		).insert()
		frappe.clear_cache(user=OWNER)
		frappe.set_user(OWNER)
		self.assertEqual(self.table("name", **ask), [["SO Cust A"]])

	def test_nothing_in_a_recipe_becomes_sql(self):
		for text in (
			"name; drop table tabUser",
			"sleep(5)",
			"sum(deal_value) + (select 1)",
			"__import__('os')",
			"deal_value if 1 else 2",
			"'x'",
			"sum(sum(deal_value))",
			"deal_value + sum(deal_value)",
			"organization * 2",
			"`name`",
			"",
			None,
		):
			self.refused(text)
		self.assertEqual(self.table("name", filters=[["name", "is", "' or 1=1 -- "]]), [])
		self.assertEqual(self.table("name", filters=[["organization", "contains", "%s %(x)s"]]), [])
		self.refused("name", filters=[["name", "or 1=1", "x"]])
		self.refused(*["name"] * 21)

	def test_only_sales_one_users(self):
		frappe.set_user(NO_ROLE)
		for call in (api.get_reports, api.get_doctypes):
			self.assertRaises(frappe.PermissionError, call)
		self.assertRaises(frappe.PermissionError, api.export, self.recipe("name"))

	# --- saved, and Excel -----------------------------------------------------------------------

	def test_saved_reports_are_the_users_own(self):
		kept = api.save(self.recipe("name"), "My deals")
		self.assertEqual([r.title for r in api.get_reports()], ["My deals"])
		api.save(self.recipe("name", "deal_value"), "My deals 2", kept["name"])
		self.assertEqual(len(api.get_saved(kept["name"])["columns"]), 2)
		self.assertRaises(frappe.ValidationError, api.save, self.recipe("nope"), "Bad")
		self.assertRaises(frappe.ValidationError, api.save, self.recipe("name"), " ")
		frappe.set_user(OTHER)
		self.assertEqual(api.get_reports(), [])
		for call in (api.get_saved, api.delete):
			self.assertRaises(frappe.DoesNotExistError, call, kept["name"])
		self.assertRaises(frappe.DoesNotExistError, api.save, self.recipe("name"), "Taken", kept["name"])
		frappe.set_user(OWNER)
		api.delete(kept["name"])
		self.assertEqual(api.get_reports(), [])

	def test_excel_has_every_row_and_the_totals_of_the_screen(self):
		asked = self.recipe(
			{"value": "organization", "label": "Customer"},
			{"value": "expected_closure_date", "by": "month"},
			"sum(deal_value)",
			title="By customer",
			sort={"column": 2},
		)
		with patch("sales_one.report_run.PAGE", 1), patch("sales_one.api.reports.make_access_log") as log:
			api.export(asked)
		sheet = openpyxl.load_workbook(io.BytesIO(frappe.response.filecontent)).active
		rows = [[cell.value for cell in line] for line in sheet.iter_rows()]
		month = frappe.utils.formatdate(nowdate(), "MMM yyyy")
		self.assertEqual(rows[0][0], "Customer")
		self.assertEqual(rows[1:3], [[self.north, month, 4000], [self.south, month, 40000]])
		self.assertEqual((rows[3][0], rows[3][2]), ("Total", 44000))
		self.assertEqual(log.call_args.kwargs["doctype"], DEAL)
		with patch("sales_one.report_run.MAX_EXPORT", 1):
			self.assertRaises(frappe.ValidationError, api.export, asked)

	# --- Jarvis ---------------------------------------------------------------------------------

	def answer(self, content: str, **reply) -> dict:
		shown = {"done": True, "text": jarvis_chat.readable(content), "error": "", "needs_approval": False}
		with (
			patch("sales_one.report_jarvis.is_ready", return_value=True),
			patch("sales_one.jarvis_chat.reply", return_value=({**shown, **reply}, content)),
		):
			return api.get_answer("CHAT", "MSG")

	def test_jarvis_writes_the_recipe_and_sales_one_checks_it(self):
		block = "Deals by customer.\n```report-recipe\n{}\n```"
		good = self.answer(block.format(json.dumps(self.recipe("organization", "sum(deal_value)"))))
		self.assertEqual((good["text"], good["problem"]), ("Deals by customer.", ""))
		self.assertEqual(self.table(*good["recipe"]["columns"], sort={"column": 1})[0], [self.north, 4000])
		for asked in (self.recipe("nope"), self.recipe("name", doctype="Salary Slip")):
			before = len(frappe.local.message_log)
			bad = self.answer(block.format(json.dumps(asked)))
			self.assertIsNone(bad["recipe"])
			self.assertTrue(bad["problem"])
			self.assertEqual(len(frappe.local.message_log), before)
		self.assertTrue(self.answer("Here.\n```report-recipe\n{broken}\n```")["problem"])
		self.assertEqual(self.answer("Which period?")["problem"], "")

	def test_the_question_carries_the_report_on_the_screen(self):
		with (
			patch("sales_one.report_jarvis.is_ready", return_value=True),
			patch("sales_one.jarvis_chat.send", return_value={"ok": True}) as send,
		):
			report_jarvis.ask("only Tiruppur", "CHAT", self.recipe("name"), "no such field")
		skill, words, chat = send.call_args.args
		self.assertEqual((skill, chat), ("sales-report-builder", "CHAT"))
		for part in ("only Tiruppur", '"doctype": "CRM Deal"', "no such field"):
			self.assertIn(part, words)
		self.assertRaises(frappe.PermissionError, report_jarvis.ask, "deals")

	def test_the_example_jarvis_is_given_works(self):
		frappe.set_user("Administrator")
		example = jarvis_chat.block("report-recipe", report_jarvis.instructions())
		self.assertEqual(Recipe(example).clean["columns"], example["columns"])
		self.assertIn("count", api.run(json.dumps(example)))

	def test_fields_to_pick_from(self):
		fields = {f["value"]: f for f in api.get_fields(DEAL)}
		self.assertEqual((fields["products"]["opens"], fields["organization"]["opens"]), ("lines", "record"))
		self.assertEqual(fields["deal_owner"]["opens"], None)
		self.assertIn("products.qty", [f["value"] for f in api.get_fields(DEAL, "products")])
		self.assertIn("organization.name", [f["value"] for f in api.get_fields(DEAL, "organization")])
		self.assertRaises(frappe.ValidationError, api.get_fields, DEAL, "deal_owner.roles")
		found = api.describe(DEAL, json.dumps(["sum(deal_value)"]))
		self.assertEqual(found["sum(deal_value)"]["kind"], "money")
