"""CRM leads and deals that wait for the sales person, for the Today screen.

- new leads: still in an Open status (e.g. New) with no activity since they came in;
- past closing: open deals whose expected closing date has gone by;
- no action: open leads and deals with no activity for the days set in Sales One Settings.
Each record shows in one list only, in that order.
"""

import frappe
from frappe.utils import add_days, get_datetime, getdate, now_datetime, nowdate

from sales_one.activity import DEAL, LEAD, last_activity

LIMIT = 8
OPEN_TYPES = ("Open", "Ongoing")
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


def for_user(user: str) -> dict:
	now = now_datetime()
	leads = _open_records(LEAD, user)
	deals = _open_records(DEAL, user)
	new_leads = [r for r in leads if _status_type(LEAD, r.status) == "Open" and not r.last_activity]
	past_closing = [
		r for r in deals if r.expected_closure_date and getdate(r.expected_closure_date) < getdate(nowdate())
	]
	shown = {r.name for r in new_leads + past_closing}
	lead_days, deal_days = no_action_days()
	return {
		"new_leads": _section(new_leads, key=lambda r: r.creation),
		"past_closing": _section(past_closing, key=lambda r: getdate(r.expected_closure_date)),
		"idle_leads": {**_section(_idle(leads, shown, add_days(now, -lead_days))), "days": lead_days},
		"idle_deals": {**_section(_idle(deals, shown, add_days(now, -deal_days))), "days": deal_days},
	}


def no_action_days() -> tuple[int, int]:
	"""Days without activity before a lead or deal counts as 'no action' (Sales One Settings; empty: 3)."""
	settings = frappe.get_cached_doc("Sales One Settings")
	return (
		settings.lead_no_action_days or DEFAULT_NO_ACTION_DAYS,
		settings.deal_no_action_days or DEFAULT_NO_ACTION_DAYS,
	)


def _open_records(doctype: str, user: str) -> list:
	"""The user's open leads or deals, with when each last had activity. Bounded to one person's records."""
	spec = SPEC[doctype]
	rows = frappe.get_list(
		doctype,
		filters={spec["owner"]: user, "status": ["in", _statuses(doctype)], **spec["filters"]},
		fields=["name", "status", "creation", "modified", *spec["title"], *spec["extra"]],
		limit_page_length=0,
	)
	activity = last_activity(doctype, [r.name for r in rows])
	now = now_datetime()
	for row in rows:
		row.doctype = doctype
		row.title = next((row.get(f) for f in spec["title"] if row.get(f)), None) or row.name
		row.last_activity = activity.get(row.name)
		row.idle_since = max(get_datetime(row.modified), row.last_activity or get_datetime(row.modified))
		row.idle_days = (now - row.idle_since).days
	return rows


def _idle(rows: list, shown: set, cutoff) -> list:
	return [r for r in rows if r.name not in shown and r.idle_since < cutoff]


def _section(rows: list, key=lambda r: r.idle_since) -> dict:
	rows = sorted(rows, key=key)
	return {"rows": [_public(r) for r in rows[:LIMIT]], "total": len(rows)}


def _public(row) -> dict:
	keep = (
		"name",
		"doctype",
		"title",
		"status",
		"creation",
		"idle_days",
		"deal_value",
		"currency",
		"expected_closure_date",
	)
	return {key: row.get(key) for key in keep}


def _statuses(doctype: str) -> list[str]:
	return frappe.get_all(f"{doctype} Status", filters={"type": ["in", OPEN_TYPES]}, pluck="name") or [""]


def _status_type(doctype: str, status: str) -> str | None:
	return frappe.get_cached_value(f"{doctype} Status", status, "type")
