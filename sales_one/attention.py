"""How Sales One reads a CRM lead and a deal: whose it is and what it is called, and after how many
days without activity one counts as 'no action'."""

import frappe

from sales_one.activity import DEAL, LEAD

DEFAULT_NO_ACTION_DAYS = 3

SPEC = {
	LEAD: {
		"owner": "lead_owner",
		"filters": {"converted": 0},
		"title": ["lead_name", "organization"],
		"extra": [],
	},
	DEAL: {
		"owner": "deal_owner",
		"filters": {},
		"title": ["organization", "lead_name"],
		"extra": ["deal_value", "currency", "expected_closure_date"],
	},
}


def no_action_days() -> tuple[int, int]:
	"""Days without activity before a lead or deal counts as 'no action' (Sales One Settings; empty: 3)."""
	settings = frappe.get_cached_doc("Sales One Settings")
	return (
		settings.lead_no_action_days or DEFAULT_NO_ACTION_DAYS,
		settings.deal_no_action_days or DEFAULT_NO_ACTION_DAYS,
	)
