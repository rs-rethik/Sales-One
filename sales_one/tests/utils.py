from contextlib import contextmanager
from unittest.mock import patch

import frappe


def make_user(email: str, *roles: str) -> str:
	if not frappe.db.exists("User", email):
		frappe.get_doc(
			{"doctype": "User", "email": email, "first_name": email.split("@")[0], "send_welcome_email": 0}
		).insert(ignore_permissions=True)
	frappe.get_doc("User", email).add_roles(*roles)
	return email


@contextmanager
def ai_answers(answer: dict):
	"""Sales One's AI, set up and answering with this JSON, without a paid call."""
	with (
		patch("sales_one.ai.is_set_up", return_value=True),
		patch("sales_one.ai.complete_json", return_value=answer) as ai,
	):
		yield ai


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


def make_lead(owner: str, first_name: str, status: str = "New") -> str:
	lead = frappe.get_doc(
		{"doctype": "CRM Lead", "first_name": first_name, "lead_owner": owner, "status": status}
	).insert(ignore_permissions=True)
	return lead.name
