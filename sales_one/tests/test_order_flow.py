from types import SimpleNamespace
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from sales_one import document_list, documents, order_flow
from sales_one.api import create as create_api
from sales_one.api import customers as customers_api
from sales_one.api import pipeline as pipeline_api
from sales_one.tests.test_create import make_item
from sales_one.tests.test_layout import make_customer
from sales_one.tests.test_today import make_deal
from sales_one.tests.utils import make_user

MAKER, HEAD, BOTH = (f"sales.one.flow.{who}@example.com" for who in ("maker", "head", "both"))
MAKES, APPROVES, CANCELS = "SO Flow Maker", "SO Flow Head", "SO Flow Canceller"
ITEM = "SO-FLOW-TEST-A"
# an order's own text field that can change after submission: a new one would alter the table, and commit
FIELD = "po_no"
STATES = (
	("Draft", 0, MAKES),
	("Awaiting Head", 0, APPROVES),
	("Approved", 1, APPROVES),
	("Awaiting Cancellation", 1, CANCELS),
	("Cancelled", 2, CANCELS),
)
MOVES = (
	("Draft", "Send for Approval", "Awaiting Head", MAKES, None),
	("Draft", "Submit", "Approved", MAKES, "doc.customer == 'nobody'"),
	("Awaiting Head", "Reject", "Draft", APPROVES, None),
	("Awaiting Head", "Approve", "Approved", APPROVES, None),
	("Approved", "Request Cancellation", "Awaiting Cancellation", CANCELS, None),
	("Awaiting Cancellation", "Approve Cancellation", "Cancelled", CANCELS, None),
	("Awaiting Cancellation", "Reject Cancellation", "Approved", CANCELS, None),
)


def make_workflow(name="SO Flow Test"):
	"""Written straight to the tables: the Workflow's own save fills the state of every order there is."""
	for role in (MAKES, APPROVES, CANCELS):
		if not frappe.db.exists("Role", role):
			frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": 1}).insert()
	doc = frappe.get_doc(
		{
			"doctype": "Workflow",
			"workflow_name": name,
			"document_type": "Sales Order",
			"workflow_state_field": FIELD,
			"is_active": 1,
			"send_email_alert": 0,
			"states": [{"state": s, "doc_status": str(d), "allow_edit": role} for s, d, role in STATES],
			"transitions": [
				{
					"state": state,
					"action": action,
					"next_state": after,
					"allowed": role,
					"condition": condition,
					"allow_self_approval": 1,
				}
				for state, action, after, role, condition in MOVES
			],
		}
	)
	doc.set_new_name()
	doc.set_parent_in_children()
	doc.db_insert()
	for row in (*doc.states, *doc.transitions):
		row.set_new_name()
		row.db_insert()
	frappe.cache.delete_value("workflow")
	return doc


class TestOrderFlow(FrappeTestCase):
	def setUp(self):
		frappe.db.savepoint("order_flow_test")
		make_workflow()
		make_item(ITEM)
		make_customer("Order Flow Test")
		make_user(MAKER, "Sales One User", "Sales User", "Employee", MAKES)
		make_user(HEAD, "Sales One User", "Sales User", "Employee", APPROVES)
		make_user(BOTH, "Sales One User", "Sales User", "Employee", MAKES, APPROVES, CANCELS)
		deal = make_deal(MAKER, "Order Flow Test")
		frappe.set_user(MAKER)
		create_api.set_record_products("CRM Deal", deal, [{"item_code": ITEM, "qty": 5, "rate": 90}])
		self.name = create_api.create_sales_order(
			{
				"party": {"doctype": "CRM Deal", "name": deal},
				"delivery_date": add_days(nowdate(), 7),
				"items": [{"item_code": ITEM, "qty": 5, "rate": 90}],
				"fields": {},
			}
		)["name"]

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="order_flow_test")
		frappe.cache.delete_value("workflow")
		frappe.clear_document_cache("Workflow", "SO Flow Test")

	def flow(self, user):
		frappe.set_user(user)
		return order_flow.of(frappe.get_doc("Sales Order", self.name))

	def act(self, user, action, state, **more):
		frappe.set_user(user)
		create_api.take_order_step(self.name, action, state, **more)

	def actions(self, user):
		return [row["action"] for row in self.flow(user)["actions"]]

	def test_whose_turn_and_who_may_act(self):
		flow = self.flow(MAKER)
		self.assertEqual((flow["state"], flow["waiting"]), ("Draft", [MAKES]))
		self.assertEqual([row["action"] for row in flow["actions"]], ["Send for Approval"])
		self.assertEqual(flow["actions"][0]["next_roles"], [APPROVES])
		self.assertEqual(self.actions(HEAD), [])
		self.assertRaises(frappe.PermissionError, self.act, HEAD, "Send for Approval", "Draft")
		self.act(MAKER, "Send for Approval", "Draft")
		flow = self.flow(MAKER)
		self.assertEqual((flow["waiting"], flow["actions"]), ([APPROVES], []))
		self.assertRaises(frappe.PermissionError, self.act, MAKER, "Approve", "Awaiting Head")
		self.assertEqual(self.actions(HEAD), ["Reject", "Approve"])

	def test_rejected_then_approved_in_the_history(self):
		self.act(MAKER, "Send for Approval", "Draft")
		self.act(HEAD, "Reject", "Awaiting Head", note="Rate <too> low")
		self.act(MAKER, "Send for Approval", "Draft")
		self.act(HEAD, "Approve", "Awaiting Head")
		flow = self.flow(MAKER)
		self.assertEqual(
			[(row["kind"], row["title"], row.get("text")) for row in flow["history"]],
			[
				("approved", "Approved", None),
				("step", "Sent for Approval", None),
				("rejected", "Rejected", "Rate <too> low"),
				("step", "Sent for Approval", None),
				("created", "Order made", None),
			],
		)
		self.assertEqual((flow["history"][2]["role"], flow["history"][2]["state"]), (APPROVES, "Draft"))
		# submitted: nobody's turn, though a cancellation can be asked for
		self.assertEqual((flow["state"], flow["waiting"]), ("Approved", []))
		self.assertEqual(frappe.db.get_value("Sales Order", self.name, "docstatus"), 1)

	def test_a_step_seen_too_late_is_refused(self):
		self.act(BOTH, "Send for Approval", "Draft")
		self.assertRaises(frappe.ValidationError, self.act, BOTH, "Send for Approval", "Draft")

	def test_who_made_it_cant_approve_it_where_the_workflow_says_so(self):
		frappe.db.set_value("Workflow Transition", {"parent": "SO Flow Test"}, "allow_self_approval", 0)
		frappe.clear_document_cache("Workflow", "SO Flow Test")
		self.assertEqual(self.actions(MAKER), [])
		self.assertEqual(self.actions(BOTH), ["Send for Approval"])

	def test_a_cancellation_waits_and_is_decided(self):
		self.act(BOTH, "Send for Approval", "Draft")
		self.act(BOTH, "Approve", "Awaiting Head")
		self.assertEqual(self.actions(BOTH), ["Request Cancellation"])
		self.act(BOTH, "Request Cancellation", "Approved")
		self.assertEqual(self.flow(MAKER)["waiting"], [CANCELS])
		self.act(BOTH, "Reject Cancellation", "Awaiting Cancellation")
		self.assertEqual(self.flow(MAKER)["history"][0]["title"], "Cancellation rejected")
		self.act(BOTH, "Request Cancellation", "Approved")
		self.act(BOTH, "Approve Cancellation", "Awaiting Cancellation")
		flow = self.flow(BOTH)
		self.assertEqual((flow["waiting"], flow["actions"]), ([], []))
		self.assertEqual(frappe.db.get_value("Sales Order", self.name, "docstatus"), 2)

	def test_a_cancellation_needs_its_reason(self):
		self.act(BOTH, "Send for Approval", "Draft")
		self.act(BOTH, "Approve", "Awaiting Head")
		with patch.object(order_flow, "_reasons", return_value=["Duplicate order", "Other"]):
			for why in ({}, {"reason": "Nothing on the list"}, {"reason": "Other", "note": " "}):
				self.assertRaises(
					frappe.ValidationError, self.act, BOTH, "Request Cancellation", "Approved", **why
				)
		self.assertEqual(self.flow(BOTH)["state"], "Approved")

	def test_a_cancellation_keeps_its_reason(self):
		frappe.set_user("Administrator")
		frappe.get_doc({"doctype": "Print Heading", "print_heading": "SO Flow Duplicate"}).insert()
		self.act(BOTH, "Send for Approval", "Draft")
		self.act(BOTH, "Approve", "Awaiting Head")
		# two fields every site has, in place of the reason's own
		with (
			patch.object(order_flow, "REASON", "select_print_heading"),
			patch.object(order_flow, "REMARKS", "dispatch_address"),
		):
			step = self.flow(BOTH)["actions"][0]
			self.assertIn("SO Flow Duplicate", step["reasons"])
			self.act(BOTH, "Request Cancellation", "Approved", reason="SO Flow Duplicate", note="Made twice")
			flow = self.flow(MAKER)
		self.assertEqual(flow["state"], "Awaiting Cancellation")
		self.assertEqual(flow["history"][0]["text"], "SO Flow Duplicate: Made twice")

	def test_the_state_on_the_page_and_in_the_list(self):
		self.act(MAKER, "Send for Approval", "Draft")
		self.assertEqual(documents.document("Sales Order", self.name)["flow"]["state"], "Awaiting Head")
		rows = document_list.page(MAKER, "orders", "draft", True)["rows"]
		self.assertEqual([row.flow_state for row in rows if row.name == self.name], ["Awaiting Head"])

	def waiting(self, user):
		"""The orders in the user's list, which their count has to match."""
		frappe.set_user(user)
		found = customers_api.get_document_list("orders", view="approval")
		self.assertEqual(found["count"], pipeline_api.get_counts()["approvals"])
		return [row.name for row in found["rows"] if row.name == self.name]

	def condition(self, text):
		"""A condition on both steps out of Awaiting Head."""
		for name in frappe.get_all(
			"Workflow Transition", {"parent": "SO Flow Test", "state": "Awaiting Head"}, pluck="name"
		):
			frappe.db.set_value("Workflow Transition", name, "condition", text)
		frappe.clear_document_cache("Workflow", "SO Flow Test")

	def test_the_orders_that_wait_for_me(self):
		# a draft is its maker's own work, not an approval
		self.assertEqual((self.waiting(MAKER), self.waiting(HEAD)), ([], []))
		self.act(MAKER, "Send for Approval", "Draft")
		self.assertEqual((self.waiting(MAKER), self.waiting(HEAD)), ([], [self.name]))
		self.act(HEAD, "Approve", "Awaiting Head")
		# approved: a cancellation can be asked for, but nobody has to
		self.assertEqual((self.waiting(HEAD), self.waiting(BOTH)), ([], []))
		self.act(BOTH, "Request Cancellation", "Approved")
		self.assertEqual((self.waiting(HEAD), self.waiting(BOTH)), ([], [self.name]))

	def test_a_step_the_order_doesnt_meet_isnt_waiting_for_me(self):
		self.act(MAKER, "Send for Approval", "Draft")
		self.condition("doc.customer == 'nobody'")
		self.assertEqual(self.waiting(HEAD), [])

	def test_a_condition_on_the_orders_items(self):
		self.act(MAKER, "Send for Approval", "Draft")
		for least, found in ((5, [self.name]), (6, [])):
			self.condition(f"doc.get('items')[0].get('qty') >= {least}")
			self.assertEqual(self.waiting(HEAD), found)

	def test_without_a_workflow_only_the_history(self):
		with patch.object(order_flow.selling, "_workflow", return_value=None):
			flow = self.flow(MAKER)
			self.assertEqual((flow["state"], flow["actions"], len(flow["history"])), (None, [], 1))
			self.assertRaises(frappe.ValidationError, self.act, MAKER, "Submit", "Draft")

	def test_steps_in_words(self):
		for action, words in (
			("Approve", "Approved"),
			("Reject Cancellation", "Cancellation rejected"),
			("Request Cancellation", "Cancellation requested"),
			("Send for T&A", "Sent for T&A"),
			("T&A Ready", "T&A Ready"),
			("File Received", "File Received"),
		):
			self.assertEqual(order_flow.past(action), words)

	def test_a_step_no_longer_in_the_workflow(self):
		gone = order_flow._step(SimpleNamespace(transitions=[]), "Draft", "Old State")
		self.assertEqual((gone["title"], gone["role"]), ("Moved to Old State", None))
