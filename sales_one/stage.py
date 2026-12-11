"""Moving a lead or deal to another status from its Sales One page, and turning a lead into a deal.

Who may do it comes from sales_one/scope.py: anyone who reaches the record can move it; converting is
for its owner or assignee. Who works on it is sales_one/assignment.py.
A Lost status needs a reason from CRM's Lost Reason list (and a note for "Other"), the same rule
CRM's own form keeps. A lead reaches a Won status ("Converted to Deal") by becoming a deal: convert makes
the deal and then sets the status, and a plain move to Won is refused while the lead has no deal. The conversion is CRM's own, so the contact, organisation and products carry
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
	if doctype == LEAD and kind == "Won" and not doc.converted:
		frappe.throw(_("Make lead {0} a deal to move it to {1}.").format(name, status))
	if kind == "Lost":
		_check_reason(lost_reason, lost_notes)
		doc.lost_reason = lost_reason
		doc.lost_notes = (lost_notes or "").strip() or None
	doc.status = status
	scope.save(doc)
	return {"status": doc.status}


def _check_reason(lost_reason: str | None, lost_notes: str | None):
	if not lost_reason or not frappe.db.exists("CRM Lost Reason", lost_reason):
		frappe.throw(_("Pick why it was lost."))
	if lost_reason == OTHER_REASON and not (lost_notes or "").strip():
		frappe.throw(_("Type why it was lost, since the reason is Other."))


def stage_names(doctype: str) -> list[dict]:
	"""The statuses a lead or deal moves through, in CRM's order, each with its type (Open, Won...)."""
	return frappe.get_all(f"{doctype} Status", fields=["name", "type"], order_by="position asc, creation asc")


def lost_reasons() -> list[str]:
	# a master list every Sales One user needs for the Move sheet, whatever their Desk roles: read as
	# CRM's own statuses are (the caller has passed Sales One's role gate)
	return frappe.get_all("CRM Lost Reason", pluck="name", order_by="creation asc", limit=50)


def convert(name: str, status: str | None = None) -> dict:
	"""CRM's own lead-to-deal conversion, then the lead's status the user picked (CRM sets Qualified).
	A lead converted before gives back its first deal."""
	from crm.fcrm.doctype.crm_lead.crm_lead import convert_to_deal

	scope.check_mine(LEAD, name, _("convert this lead"))
	deal = convert_to_deal(lead=name, if_converted="Return Existing")
	if status:
		move(LEAD, name, status, None, None)
	return {"doctype": DEAL, "name": deal}


def deal_of(lead: str) -> str | None:
	"""The deal made from the lead, when the user reaches it."""
	if not frappe.has_permission(DEAL, "read"):
		return None
	found, table = scope.query(DEAL, ["name"])
	deals = found.where(table.lead == lead).limit(1).run(pluck=True)
	return deals[0] if deals else None
