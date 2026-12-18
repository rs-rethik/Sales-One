"""Who reaches which lead and deal in Sales One (sales_one/scope.py).

The hierarchy mirrors the client's: a manager over everything, a regional manager with a region and a
team, and Sales Persons under them, plus a second region to prove nothing leaks across.

	Sales Team
	└─ SO Head               (Sales One Manager)
	   ├─ SO North Head      (Regional Manager, manages region "SO North" → "SO North City")
	   │  ├─ SO North One    (Sales One User)
	   │  └─ SO North Two    (Sales One User)
	   └─ SO South Head      (Regional Manager, manages region "SO South")
	      └─ SO South One    (Sales One User)
"""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from sales_one import role_permissions, scope
from sales_one.tests.utils import make_user

HEAD = "so.scope.head@example.com"
NORTH_HEAD = "so.scope.north.head@example.com"
NORTH_ONE = "so.scope.north.one@example.com"
NORTH_TWO = "so.scope.north.two@example.com"
SOUTH_HEAD = "so.scope.south.head@example.com"
SOUTH_ONE = "so.scope.south.one@example.com"
LOOSE = "so.scope.loose@example.com"  # the role, but no Sales Person
NO_ROLE = "so.scope.norole@example.com"
LEAD = "CRM Lead"
DEAL = "CRM Deal"


def make_territory(name: str, parent: str | None = None, manager: str | None = None, group: int = 0) -> str:
	if not frappe.db.exists("CRM Territory", name):
		root = frappe.db.get_value("CRM Territory", {"parent_crm_territory": ["in", ["", None]]})
		frappe.get_doc(
			{
				"doctype": "CRM Territory",
				"territory_name": name,
				"parent_crm_territory": parent or root,
				"territory_manager": manager,
				"is_group": group,
			}
		).insert(ignore_permissions=True)
	return name


def make_sales_person(name: str, user: str | None, parent: str = "Sales Team", group: int = 0) -> str:
	"""A Sales Person linked to the user the way the site does it: Sales Person → Employee → user_id."""
	employee = None
	if user:
		employee = frappe.db.get_value("Employee", {"user_id": user})
		if not employee:
			employee = (
				frappe.get_doc(
					{
						"doctype": "Employee",
						"first_name": name,
						"company": frappe.db.get_value("Company", {}),
						"gender": frappe.db.get_value("Gender", {}),
						"date_of_birth": "1990-01-01",
						"date_of_joining": "2020-01-01",
						"user_id": user,
						"create_user_permission": 0,
					}
				)
				.insert(ignore_permissions=True)
				.name
			)
	if not frappe.db.exists("Sales Person", name):
		frappe.get_doc(
			{
				"doctype": "Sales Person",
				"sales_person_name": name,
				"parent_sales_person": parent,
				"is_group": group,
				"employee": employee,
				"enabled": 1,
			}
		).insert(ignore_permissions=True)
	return name


def make_hierarchy():
	role_permissions.apply()
	make_user(HEAD, "Sales One Manager")
	for user in (NORTH_HEAD, SOUTH_HEAD):
		make_user(user, "Sales One Regional Manager")
	for user in (NORTH_ONE, NORTH_TWO, SOUTH_ONE, LOOSE):
		make_user(user, "Sales One User")
	make_user(NO_ROLE)
	make_territory("SO North", manager=NORTH_HEAD, group=1)
	make_territory("SO North City", parent="SO North")
	make_territory("SO South", manager=SOUTH_HEAD, group=1)
	make_sales_person("SO Head", HEAD, group=1)
	make_sales_person("SO North Head", NORTH_HEAD, parent="SO Head", group=1)
	make_sales_person("SO North One", NORTH_ONE, parent="SO North Head")
	make_sales_person("SO North Two", NORTH_TWO, parent="SO North Head")
	make_sales_person("SO South Head", SOUTH_HEAD, parent="SO Head", group=1)
	make_sales_person("SO South One", SOUTH_ONE, parent="SO South Head")
	scope.clear()


def make_lead(first_name: str, owner: str | None = None, territory: str | None = None) -> str:
	return (
		frappe.get_doc(
			{
				"doctype": LEAD,
				"first_name": first_name,
				"lead_owner": owner,
				"territory": territory,
				"status": "New",
			}
		)
		.insert(ignore_permissions=True)
		.name
	)


def reached(user: str, doctype: str = LEAD, mine: bool = False) -> set[str]:
	frappe.set_user(user)
	try:
		found, table = scope.query(doctype, ["name"], mine=mine)
		return set(found.where(table.name.isin(list(RECORDS.values()))).run(pluck=True))
	finally:
		frappe.set_user("Administrator")


RECORDS: dict[str, str] = {}


class TestScope(FrappeTestCase):
	def setUp(self):
		frappe.db.savepoint("scope_test")
		make_hierarchy()
		RECORDS.clear()
		RECORDS.update(
			{
				"north_one": make_lead("North One Lead", NORTH_ONE, "SO North City"),
				"north_two_elsewhere": make_lead("North Two Elsewhere", NORTH_TWO, "SO South"),
				"north_unowned": make_lead("North Unowned", None, "SO North City"),
				"south_one": make_lead("South One Lead", SOUTH_ONE, "SO South"),
				"nowhere": make_lead("Nobody Nowhere"),
			}
		)

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="scope_test")
		scope.clear()

	def names(self, *keys: str) -> set[str]:
		return {RECORDS[key] for key in keys}

	def test_manager_reaches_everything(self):
		self.assertEqual(reached(HEAD), set(RECORDS.values()))

	def test_sales_person_reaches_their_own_and_their_region(self):
		# their own lead, the unowned lead in the region, and nothing from the other region
		self.assertEqual(reached(NORTH_ONE), self.names("north_one", "north_unowned"))
		# a lead of theirs outside the region stays theirs; a teammate's lead in the region is reached too
		self.assertEqual(reached(NORTH_TWO), self.names("north_one", "north_unowned", "north_two_elsewhere"))
		self.assertEqual(reached(NORTH_TWO, mine=True), self.names("north_two_elsewhere"))

	def test_regional_manager_reaches_the_region_and_the_team(self):
		self.assertEqual(reached(NORTH_HEAD), self.names("north_one", "north_unowned", "north_two_elsewhere"))
		# the south head reaches the south region, which holds a north Sales Person's lead
		self.assertEqual(reached(SOUTH_HEAD), self.names("south_one", "north_two_elsewhere"))

	def test_a_lead_with_no_owner_and_no_territory_is_the_managers(self):
		for user in (NORTH_HEAD, NORTH_ONE, SOUTH_ONE):
			self.assertNotIn(RECORDS["nowhere"], reached(user))
		self.assertIn(RECORDS["nowhere"], reached(HEAD))

	def test_an_assigned_record_is_reached_outside_the_region(self):
		from frappe.desk.form import assign_to

		assign_to.add({"doctype": LEAD, "name": RECORDS["south_one"], "assign_to": [NORTH_ONE]})
		self.assertIn(RECORDS["south_one"], reached(NORTH_ONE))
		self.assertIn(RECORDS["south_one"], reached(NORTH_ONE, mine=True))
		# the regional manager reaches what is assigned to the team
		self.assertIn(RECORDS["south_one"], reached(NORTH_HEAD))

	def test_out_of_scope_and_unknown_names_are_refused_alike(self):
		frappe.set_user(NORTH_ONE)
		scope.check_access(LEAD, RECORDS["north_unowned"], "write")
		for name in (RECORDS["south_one"], "CRM-LEAD-DOES-NOT-EXIST"):
			with self.assertRaisesRegex(frappe.PermissionError, "isn't in your leads and deals"):
				scope.check_access(LEAD, name)
		self.assertFalse(scope.can(LEAD, RECORDS["south_one"]))

	def test_a_user_without_a_sales_one_role_is_refused(self):
		frappe.set_user(NO_ROLE)
		with self.assertRaises(frappe.PermissionError):
			scope.check_access(LEAD, RECORDS["north_one"])
		with self.assertRaises(frappe.PermissionError):
			scope.query(LEAD, ["name"])

	def test_role_without_a_sales_person_reaches_only_their_own(self):
		mine = make_lead("Loose Lead", LOOSE, "SO North City")
		RECORDS["loose"] = mine
		self.assertEqual(reached(LOOSE), {mine})
		self.assertIsNone(scope.get(LOOSE).sales_person)

	def test_scope_follows_a_move_in_the_tree(self):
		self.assertNotIn(RECORDS["south_one"], reached(NORTH_ONE))
		person = frappe.get_doc("Sales Person", "SO North One")
		person.parent_sales_person = "SO South Head"
		person.save(ignore_permissions=True)
		# the save cleared the cached scope: the Sales Person now has the south region
		self.assertEqual(reached(NORTH_ONE), self.names("north_one", "south_one", "north_two_elsewhere"))

	def test_a_sales_person_in_the_region_can_update_a_teammates_lead(self):
		frappe.set_user(NORTH_TWO)
		lead = scope.doc(LEAD, RECORDS["north_one"], "write")
		lead.job_title = "Purchase Head"
		scope.save(lead)
		frappe.set_user("Administrator")
		self.assertEqual(frappe.db.get_value(LEAD, RECORDS["north_one"], "job_title"), "Purchase Head")
		self.assertEqual(frappe.db.get_value(LEAD, RECORDS["north_one"], "modified_by"), NORTH_TWO)
		frappe.set_user(SOUTH_ONE)
		with self.assertRaises(frappe.PermissionError):
			scope.save(frappe.get_doc(LEAD, RECORDS["north_one"]))

	def test_only_regional_managers_and_above_may_reassign(self):
		self.assertTrue(scope.may_reassign(HEAD))
		self.assertTrue(scope.may_reassign(NORTH_HEAD))
		self.assertFalse(scope.may_reassign(NORTH_ONE))

	def test_deals_follow_the_same_rule(self):
		organization = "SO Scope Mills Test"
		frappe.get_doc({"doctype": "CRM Organization", "organization_name": organization}).insert(
			ignore_permissions=True
		)
		deal = (
			frappe.get_doc(
				{
					"doctype": DEAL,
					"organization": organization,
					"deal_owner": NORTH_ONE,
					"territory": "SO North City",
					"status": frappe.db.get_value("CRM Deal Status", {"type": "Open"}),
				}
			)
			.insert(ignore_permissions=True)
			.name
		)
		RECORDS["deal"] = deal
		self.assertIn(deal, reached(NORTH_TWO, DEAL))
		self.assertIn(deal, reached(NORTH_HEAD, DEAL))
		self.assertNotIn(deal, reached(SOUTH_ONE, DEAL))

	def test_team_shows_everyone_the_team_or_only_yourself(self):
		from sales_one import team

		def shown(user):
			return {row["user"] for row in team.overview(user)["rows"]}

		self.assertTrue({NORTH_HEAD, NORTH_ONE, NORTH_TWO, SOUTH_HEAD, SOUTH_ONE} <= shown(HEAD))
		self.assertNotIn(HEAD, shown(HEAD))
		self.assertEqual(shown(NORTH_HEAD), {NORTH_HEAD, NORTH_ONE, NORTH_TWO})
		self.assertEqual(shown(NORTH_ONE), {NORTH_ONE})
		self.assertEqual(
			[team.overview(u)["reach"] for u in (HEAD, NORTH_HEAD, NORTH_ONE)], ["all", "team", "me"]
		)

	def test_their_deals_stay_within_the_scope(self):
		from sales_one import pipeline

		status = frappe.db.get_value("CRM Deal Status", {"type": "Open"})
		north = frappe.get_doc({"doctype": DEAL, "deal_owner": NORTH_ONE, "status": status})
		north.insert(ignore_permissions=True)
		south = frappe.get_doc({"doctype": DEAL, "deal_owner": SOUTH_ONE, "status": status})
		south.insert(ignore_permissions=True)

		def their_deals(user, owner):
			frappe.set_user(user)
			try:
				found = pipeline.deals(user, reach="team", owner=owner)
				return {row.name for column in found["columns"] for row in column["rows"]}
			finally:
				frappe.set_user("Administrator")

		self.assertEqual(their_deals(NORTH_HEAD, NORTH_ONE), {north.name})
		self.assertEqual(their_deals(NORTH_HEAD, SOUTH_ONE), set())
		self.assertEqual(their_deals(HEAD, SOUTH_ONE), {south.name})

	def test_a_teammates_deal_opens_in_the_quick_look_with_its_name(self):
		from sales_one.api import today as today_api

		organization = "SO Quick Look Mills Test"
		frappe.get_doc({"doctype": "CRM Organization", "organization_name": organization}).insert(
			ignore_permissions=True
		)
		won = frappe.db.get_value("CRM Deal Status", {"type": "Won"}, order_by="position asc")
		deal = frappe.get_doc(
			{"doctype": DEAL, "organization": organization, "deal_owner": NORTH_ONE, "status": won}
		).insert(ignore_permissions=True)
		frappe.set_user(NORTH_HEAD)
		try:
			record = today_api.get_record(DEAL, deal.name)
		finally:
			frappe.set_user("Administrator")
		# CRM's list permission hid a teammate's title, so the quick look showed the deal's ID
		self.assertEqual(record["title"], organization)
		self.assertEqual([p["name"] for p in record["people"]], [NORTH_ONE])


class TestRolePermissions(FrappeTestCase):
	def setUp(self):
		frappe.db.savepoint("role_permissions_test")

	def tearDown(self):
		frappe.db.rollback(save_point="role_permissions_test")

	def test_desk_roles_keep_their_rights(self):
		"""Adding the Sales One rows leaves every other role's rights as they were."""
		doctypes = [d for d in role_permissions.ROLE_PERMISSIONS if frappe.db.exists("DocType", d)]
		for doctype in doctypes:
			frappe.db.delete("Custom DocPerm", {"parent": doctype, "role": ["in", role_permissions.ROLES]})
		before = {doctype: _other_rows(doctype) for doctype in doctypes}
		role_permissions.apply()
		for doctype in doctypes:
			self.assertEqual(_other_rows(doctype), before[doctype], doctype)
		for role in role_permissions.ROLES:
			row = frappe.db.get_value(
				"Custom DocPerm",
				{"parent": LEAD, "role": role},
				["read", "write", "create", "delete", "export", "print", "share", "report"],
				as_dict=True,
			)
			self.assertEqual(
				(row.read, row.write, row.create, row.delete, row.export, row.print, row.share, row.report),
				(1, 1, 1, 0, 0, 0, 0, 0),
			)
			self.assertEqual(frappe.db.get_value("Role", role, "desk_access"), 0)


def _other_rows(doctype: str) -> list[tuple]:
	"""The rights of every role that isn't Sales One's: the custom rows when the doctype has any, else
	the standard ones (Frappe copies those across the first time a row is added)."""
	fields = ["role", "permlevel", "if_owner", "read", "write", "create", "delete", "submit", "export"]
	table = "Custom DocPerm" if frappe.db.exists("Custom DocPerm", {"parent": doctype}) else "DocPerm"
	rows = frappe.get_all(
		table,
		filters={"parent": doctype, "role": ["not in", role_permissions.ROLES]},
		fields=fields,
		order_by="role, permlevel, if_owner",
	)
	return [tuple(row[field] for field in fields) for row in rows]


class TestScopedScreens(FrappeTestCase):
	"""The scope through Sales One's own endpoints: lists, a record, a move, a reassignment."""

	def setUp(self):
		frappe.db.savepoint("scoped_screens_test")
		make_hierarchy()
		self.north = make_lead("North One Lead", NORTH_ONE, "SO North City")
		self.south = make_lead("South One Lead", SOUTH_ONE, "SO South")
		self.unowned = make_lead("North Unowned", None, "SO North City")

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="scoped_screens_test")
		scope.clear()

	def names(self, **kwargs) -> set[str]:
		from sales_one.api import pipeline as pipeline_api

		return {row.name for column in pipeline_api.get_leads(**kwargs)["columns"] for row in column["rows"]}

	def test_lists_follow_the_scope(self):
		frappe.set_user(NORTH_TWO)
		self.assertEqual(self.names(), set())
		self.assertEqual(self.names(reach="team"), {self.north, self.unowned})
		frappe.set_user(NORTH_HEAD)
		self.assertEqual(self.names(reach="unassigned"), {self.unowned})
		frappe.set_user(HEAD)
		self.assertTrue({self.north, self.south, self.unowned} <= self.names(reach="team"))

	def test_a_manager_lists_the_leads_of_people_outside_sales_one(self):
		from sales_one.api import pipeline as pipeline_api

		outside = make_lead("Desk Owner Lead", NO_ROLE)
		frappe.set_user(HEAD)
		self.assertIn(outside, self.names(reach="team"))
		self.assertEqual(self.names(reach="team", owner=NO_ROLE), {outside})
		# the person filter offers a manager the Sales Persons who own a lead, not an owner without one
		offered = {row.name for row in pipeline_api.get_owners(LEAD)}
		self.assertTrue({NORTH_ONE, SOUTH_ONE} <= offered)
		self.assertFalse({NO_ROLE, NORTH_TWO} & offered)
		frappe.set_user(NORTH_HEAD)
		self.assertEqual(
			{row.name for row in pipeline_api.get_owners(LEAD)}, {NORTH_HEAD, NORTH_ONE, NORTH_TWO}
		)

	def test_a_status_shows_a_page_and_counts_every_lead(self):
		from sales_one import pipeline
		from sales_one.api import pipeline as pipeline_api

		mine = {make_lead(f"Paged Lead {n}", NORTH_ONE) for n in range(5)} | {self.north}
		frappe.set_user(NORTH_ONE)
		with patch.object(pipeline, "PAGE", 2):
			column = next(c for c in pipeline_api.get_leads()["columns"] if c["stage"] == "New")
			self.assertEqual((len(column["rows"]), column["count"]), (2, 6))
			shown = [row.name for row in column["rows"]]
			while len(shown) < column["count"]:
				shown += [row.name for row in pipeline_api.get_more_leads(len(shown), "New")]
		self.assertEqual((len(shown), set(shown)), (6, mine))

	def test_converted_and_lost_leads_have_their_own_lists(self):
		from sales_one import pipeline

		lost = next(s.name for s in pipeline.stages(LEAD) if s.type == "Lost")
		frappe.db.set_value(LEAD, self.north, "converted", 1)
		frappe.db.set_value(LEAD, self.south, "status", lost)
		frappe.set_user(HEAD)
		wide = self.names(reach="team")
		self.assertIn(self.unowned, wide)
		self.assertFalse({self.north, self.south} & wide)
		self.assertIn(self.north, self.names(reach="team", view="converted"))
		self.assertNotIn(self.south, self.names(reach="team", view="converted"))
		self.assertIn(self.south, self.names(reach="team", view="lost"))
		with self.assertRaisesRegex(frappe.ValidationError, "Pick one of"):
			self.names(view="closed")

	def test_search_and_a_record_stop_at_the_scope(self):
		from sales_one.api import pipeline as pipeline_api
		from sales_one.api import search as search_api

		frappe.set_user(NORTH_TWO)
		found = search_api.search_everything("One Lead")["leads"]
		self.assertEqual([row.name for row in found], [self.north])
		record = pipeline_api.get_record(LEAD, self.north)
		self.assertEqual(
			(record["can_edit"], record["is_mine"], record["can_reassign"]), (True, False, False)
		)
		self.assertTrue(any(item["kind"] == "created" for item in record["timeline"]))
		with self.assertRaises(frappe.PermissionError):
			pipeline_api.get_record(LEAD, self.south)
		with self.assertRaises(frappe.PermissionError):
			pipeline_api.move_stage(LEAD, self.south, "Contacted")

	def test_a_teammate_moves_a_lead_but_only_its_owner_converts_it(self):
		from sales_one.api import pipeline as pipeline_api

		frappe.set_user(NORTH_TWO)
		pipeline_api.move_stage(LEAD, self.north, "Contacted")
		self.assertEqual(frappe.db.get_value(LEAD, self.north, "status"), "Contacted")
		with self.assertRaisesRegex(frappe.PermissionError, "can convert this lead"):
			pipeline_api.convert_lead(self.north)

	def test_a_won_status_makes_the_lead_a_deal_first(self):
		from sales_one.api import pipeline as pipeline_api

		won = frappe.get_all("CRM Lead Status", filters={"type": "Won"}, pluck="name", limit=1)
		if not won:
			self.skipTest("this site has no Won lead status")
		frappe.set_user(NORTH_ONE)
		with self.assertRaisesRegex(frappe.ValidationError, "a deal"):
			pipeline_api.move_stage(LEAD, self.north, won[0])
		deal = pipeline_api.convert_lead(self.north, won[0])
		self.assertTrue(frappe.db.exists("CRM Deal", deal["name"]))
		self.assertEqual(frappe.db.get_value(LEAD, self.north, ["status", "converted"]), (won[0], 1))

	def test_a_regional_manager_assigns_within_the_team(self):
		from sales_one.api import pipeline as pipeline_api

		frappe.set_user(NORTH_ONE)
		with self.assertRaises(frappe.PermissionError):
			pipeline_api.assign(LEAD, self.north, NORTH_TWO, [])
		frappe.set_user(NORTH_HEAD)
		self.assertEqual(
			{row.name for row in pipeline_api.get_assignees()}, {NORTH_HEAD, NORTH_ONE, NORTH_TWO}
		)
		with self.assertRaisesRegex(frappe.ValidationError, "isn't someone you can give this to"):
			pipeline_api.assign(LEAD, self.north, SOUTH_ONE, [])
		with self.assertRaisesRegex(frappe.ValidationError, "isn't someone you can give this to"):
			pipeline_api.assign(LEAD, self.north, NORTH_TWO, [SOUTH_ONE])
		people = pipeline_api.assign(LEAD, self.north, NORTH_TWO, [])
		self.assertEqual([(p["name"], p["is_owner"]) for p in people], [(NORTH_TWO, True)])
		frappe.set_user("Administrator")
		self.assertEqual(frappe.db.get_value(LEAD, self.north, "lead_owner"), NORTH_TWO)
		# CRM moved the assignment with the owner, and the timeline says who gave it to whom
		self.assertIn(NORTH_TWO, frappe.db.get_value(LEAD, self.north, "_assign"))
		self.assertTrue(
			frappe.db.exists(
				"Comment",
				{"reference_name": self.north, "comment_type": "Info", "content": ["like", "%gave this to%"]},
			)
		)

	def test_several_people_work_on_one_lead(self):
		from sales_one.api import pipeline as pipeline_api

		frappe.set_user(NORTH_HEAD)
		people = pipeline_api.assign(LEAD, self.north, NORTH_ONE, [NORTH_ONE, NORTH_TWO, NORTH_HEAD])
		self.assertEqual(
			[(p["name"], p["is_owner"]) for p in people],
			[(NORTH_ONE, True), (NORTH_TWO, False), (NORTH_HEAD, False)],
		)
		# everyone assigned reaches it, a Sales Person of another region does not
		self.assertIn(self.north, reached(NORTH_TWO, mine=True))
		self.assertNotIn(self.north, reached(SOUTH_ONE))
		# taking one off leaves the rest, and the owner can't be left out
		frappe.set_user(NORTH_HEAD)
		people = pipeline_api.assign(LEAD, self.north, NORTH_ONE, [NORTH_HEAD])
		self.assertEqual([p["name"] for p in people], [NORTH_ONE, NORTH_HEAD])
		self.assertNotIn(self.north, reached(NORTH_TWO, mine=True))
		frappe.set_user(NORTH_HEAD)
		with self.assertRaisesRegex(frappe.ValidationError, "Pick who owns"):
			pipeline_api.assign(LEAD, self.north, "", [NORTH_HEAD])

	def test_a_new_owner_brings_their_sales_person(self):
		from sales_one import assignment

		if not frappe.get_meta(DEAL).has_field(assignment.SALES_PERSON_FIELD):
			self.skipTest("this site has no Sales Person field on deals")
		deal = frappe.get_doc({"doctype": DEAL, "deal_owner": NORTH_ONE, "status": "Qualification"})
		deal.set(assignment.SALES_PERSON_FIELD, "SO North One")
		deal.insert(ignore_permissions=True)
		frappe.set_user(NORTH_HEAD)
		assignment.assign(DEAL, deal.name, NORTH_TWO, [])
		frappe.set_user("Administrator")
		self.assertEqual(frappe.db.get_value(DEAL, deal.name, assignment.SALES_PERSON_FIELD), "SO North Two")
