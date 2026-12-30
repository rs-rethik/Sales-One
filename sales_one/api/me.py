"""Me and Team API for the Sales One app. The work is in sales_one/me.py and sales_one/team.py."""

import frappe

from sales_one import access, expenses, me, team


@frappe.whitelist(methods=["GET"])
def get_me() -> dict:
	access.require_user()
	return me.summary(frappe.session.user)


@frappe.whitelist(methods=["GET"])
def get_profile() -> dict:
	access.require_user()
	return me.profile(frappe.session.user)


@frappe.whitelist(methods=["GET"])
def get_claims(start: int = 0, limit: int = 0) -> dict:
	"""My claims: the user's own expense claims, a page at a time."""
	access.require_user()
	return expenses.my_claims(start, limit)


@frappe.whitelist(methods=["GET"])
def get_claim(name: str) -> dict:
	access.require_user()
	return expenses.claim_details(name)


@frappe.whitelist(methods=["GET"])
def get_team(period: str = "month") -> dict:
	"""The people the user may see (team.members): everyone for a manager, their team for a regional
	manager, only themselves for a sales person."""
	access.require_user()
	if period not in team.PERIODS:
		frappe.throw(frappe._("Pick one of {0}, not {1}.").format(", ".join(team.PERIODS), period))
	return team.overview(frappe.session.user, period)
