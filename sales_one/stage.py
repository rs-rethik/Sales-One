"""Moving a lead or deal to another status from its Sales One page, and turning a lead into a deal.

Both run with the salesperson's own permissions: only someone who may edit the record can move it.
A Lost status needs a reason from CRM's Lost Reason list (and a note for "Other"), the same rule
CRM's own form keeps. The conversion is CRM's own, so the contact, organisation and products carry
over the way they do in CRM.
"""

import frappe
from frappe import _

from sales_one.activity import DEAL, LEAD

OTHER_REASON = "Other"


def move(doctype: str, name: str, status: str, lost_reason: str | None, lost_notes: str | None) -> dict:
	if doctype not in (LEAD, DEAL):
		frappe.throw(_("Only a lead or a deal can be moved, not {0}.").format(doctype))
	doc = frappe.get_doc(doctype, name)
	doc.check_permission("write")
	kind = frappe.db.get_value(f"{doctype} Status", status, "type")
	if not kind:
		frappe.throw(_("{0} isn't one of the statuses here.").format(status))
	if kind == "Lost":
		_check_reason(lost_reason, lost_notes)
		doc.lost_reason = lost_reason
		doc.lost_notes = (lost_notes or "").strip() or None
	doc.status = status
	doc.save()
	return {"status": doc.status}


def _check_reason(lost_reason: str | None, lost_notes: str | None):
	if not lost_reason or not frappe.db.exists("CRM Lost Reason", lost_reason):
		frappe.throw(_("Pick why it was lost."))
	if lost_reason == OTHER_REASON and not (lost_notes or "").strip():
		frappe.throw(_("Type why it was lost, since the reason is Other."))


def lost_reasons() -> list[str]:
	return frappe.get_list("CRM Lost Reason", pluck="name", order_by="creation asc", limit_page_length=50)


def convert(name: str) -> dict:
	"""CRM's own lead-to-deal conversion. A lead converted before gives back its first deal."""
	from crm.fcrm.doctype.crm_lead.crm_lead import convert_to_deal

	frappe.get_doc(LEAD, name).check_permission("write")
	deal = convert_to_deal(lead=name, if_converted="Return Existing")
	return {"doctype": DEAL, "name": deal}


def deal_of(lead: str) -> str | None:
	"""The deal made from the lead, when the user may open it."""
	deals = frappe.get_list(DEAL, filters={"lead": lead}, pluck="name", limit_page_length=1)
	return deals[0] if deals else None
