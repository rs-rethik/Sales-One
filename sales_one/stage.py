"""Moving a lead or deal to another status from its Sales One page, and turning a lead into a deal.

Who may do it comes from sales_one/scope.py: anyone who reaches the record can move it; giving it to
someone else is for Regional Managers and above; converting is for its owner or assignee.
A Lost status needs a reason from CRM's Lost Reason list (and a note for "Other"), the same rule
CRM's own form keeps. The conversion is CRM's own, so the contact, organisation and products carry
over the way they do in CRM.
"""

import frappe
from frappe import _

from sales_one import scope
from sales_one.activity import DEAL, LEAD

OTHER_REASON = "Other"


def move(doctype: str, name: str, status: str, lost_reason: str | None, lost_notes: str | None) -> dict:
	if doctype not in (LEAD, DEAL):
		frappe.throw(_("Only a lead or a deal can be moved, not {0}.").format(doctype))
	doc = scope.doc(doctype, name, "write")
	kind = frappe.db.get_value(f"{doctype} Status", status, "type")
	if not kind:
		frappe.throw(_("{0} isn't one of the statuses here.").format(status))
	if kind == "Lost":
		_check_reason(lost_reason, lost_notes)
		doc.lost_reason = lost_reason
		doc.lost_notes = (lost_notes or "").strip() or None
	doc.status = status
	scope.save(doc)
	return {"status": doc.status}


def reassign(doctype: str, name: str, user: str) -> dict:
	"""Give the lead or deal to another Sales One user. Frappe CRM moves the assignment and the share
	when the owner changes; the record's timeline says who gave it to whom."""
	if not scope.may_reassign():
		frappe.throw(
			_("Only a regional manager or a manager can give a record to someone else."),
			frappe.PermissionError,
		)
	doc = scope.doc(doctype, name, "write")
	if user not in [row.name for row in scope.assignees()]:
		frappe.throw(_("{0} isn't someone you can give this to. Pick a person from the list.").format(user))
	field = scope.OWNER[doctype]
	previous = doc.get(field)
	if previous == user:
		return {"owner": user, "owner_name": frappe.utils.get_fullname(user)}
	doc.set(field, user)
	scope.save(doc)
	doc.add_comment(
		"Info",
		_("{0} gave this to {1} (it was with {2}).").format(
			frappe.utils.get_fullname(frappe.session.user),
			frappe.utils.get_fullname(user),
			frappe.utils.get_fullname(previous) if previous else _("nobody"),
		),
	)
	return {"owner": user, "owner_name": frappe.utils.get_fullname(user)}


def _check_reason(lost_reason: str | None, lost_notes: str | None):
	if not lost_reason or not frappe.db.exists("CRM Lost Reason", lost_reason):
		frappe.throw(_("Pick why it was lost."))
	if lost_reason == OTHER_REASON and not (lost_notes or "").strip():
		frappe.throw(_("Type why it was lost, since the reason is Other."))


def lost_reasons() -> list[str]:
	# a master list every Sales One user needs for the Move sheet, whatever their Desk roles: read as
	# CRM's own statuses are (the caller has passed Sales One's role gate)
	return frappe.get_all("CRM Lost Reason", pluck="name", order_by="creation asc", limit=50)


def convert(name: str) -> dict:
	"""CRM's own lead-to-deal conversion. A lead converted before gives back its first deal."""
	from crm.fcrm.doctype.crm_lead.crm_lead import convert_to_deal

	scope.check_mine(LEAD, name, _("convert this lead"))
	deal = convert_to_deal(lead=name, if_converted="Return Existing")
	return {"doctype": DEAL, "name": deal}


def deal_of(lead: str) -> str | None:
	"""The deal made from the lead, when the user reaches it."""
	if not frappe.has_permission(DEAL, "read"):
		return None
	found, table = scope.query(DEAL, ["name"])
	deals = found.where(table.lead == lead).limit(1).run(pluck=True)
	return deals[0] if deals else None
