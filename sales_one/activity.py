"""When a CRM lead or deal last had real activity: a call, note, comment, email, task or WhatsApp.

The same sources Pranera CRM's idle follow-up uses (pranera_crm/owner_follow_up.py), so both apps
agree on what "no action" means. Editing the record itself counts too (its `modified`). An email the
system sends by itself (sales_one/meta_lead_email.py) is nobody's action and doesn't count.
"""

import frappe
from frappe.query_builder.functions import Max
from frappe.utils import get_datetime

LEAD, DEAL = "CRM Lead", "CRM Deal"

# (doctype, field holding the record's doctype or None, field holding its name, time field)
SOURCES = [
	("Comment", "reference_doctype", "reference_name", "creation"),
	("Communication", "reference_doctype", "reference_name", "creation"),
	("FCRM Note", "reference_doctype", "reference_docname", "modified"),
	("CRM Call Log", "reference_doctype", "reference_docname", "modified"),
	("CRM Task", "reference_doctype", "reference_docname", "modified"),
	("WhatsApp Message", "reference_doctype", "reference_name", "creation"),
	("Periskope Message", None, {LEAD: "crm_lead", DEAL: "crm_deal"}, "creation"),
]


def last_activity(doctype: str, names: list[str]) -> dict:
	"""{record name: time of its latest activity}, for records the caller already may read."""
	latest = {}
	if not names:
		return latest
	for source, doctype_field, name_field, time_field in SOURCES:
		field = name_field.get(doctype) if isinstance(name_field, dict) else name_field
		if not field or not frappe.db.table_exists(source) or not frappe.get_meta(source).has_field(field):
			continue
		for record, at in _latest_per_record(source, doctype_field, doctype, field, time_field, names):
			at = get_datetime(at)
			if record and (record not in latest or at > latest[record]):
				latest[record] = at
	return latest


def _latest_per_record(source, doctype_field, doctype, field, time_field, names):
	table = frappe.qb.DocType(source)
	query = (
		frappe.qb.from_(table)
		.select(table[field], Max(table[time_field]))
		.where(table[field].isin(names))
		.groupby(table[field])
	)
	if doctype_field:
		query = query.where(table[doctype_field] == doctype)
	if source == "Comment":
		query = query.where(table.comment_type == "Comment")
	if source == "Communication":
		query = query.where(table.communication_type != "Automated Message")
	return query.run()
