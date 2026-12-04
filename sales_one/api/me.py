"""Me and Team API for the Sales One app. The work is in sales_one/me.py and sales_one/team.py."""

import frappe

from sales_one import attendance, me, team


@frappe.whitelist(methods=["GET"])
def get_me() -> dict:
	attendance.require_started_day()
	return me.summary(frappe.session.user)


@frappe.whitelist(methods=["GET"])
def get_team(period: str = "month") -> dict:
	"""The people the user may see (team.members): everyone for a manager, their team for a regional
	manager, only themselves for a sales person."""
	attendance.require_started_day()
	if period not in team.PERIODS:
		frappe.throw(frappe._("Pick one of {0}, not {1}.").format(", ".join(team.PERIODS), period))
	return team.overview(frappe.session.user, period)


@frappe.whitelist(methods=["GET"])
def get_team_day(user: str) -> dict:
	"""A teammate's day so far (check-ins with where they were, status changes, check-out), for
	someone who may see them on Team: a manager, their regional manager, or themselves."""
	attendance.require_started_day()
	return team.day(frappe.session.user, user)
