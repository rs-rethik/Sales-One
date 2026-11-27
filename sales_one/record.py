"""One CRM deal or lead for its Sales One screen: details, next step, timeline, products, quotes and
files."""

import re

import frappe
from frappe import _
from frappe.utils import strip_html

from sales_one.activity import DEAL, LEAD
from sales_one.attention import SPEC
from sales_one.customer_setup import customer_of_deal
from sales_one.pipeline import OPEN_TASK
from sales_one.stage import deal_of, lost_reasons

FIELDS = {
	DEAL: [
		"name",
		"status",
		"organization",
		"lead_name",
		"first_name",
		"deal_value",
		"currency",
		"mobile_no",
		"email",
		"deal_owner",
		"territory",
		"source",
		"expected_closure_date",
		"probability",
		"next_step",
		"lost_reason",
		"lost_notes",
		"creation",
	],
	LEAD: [
		"name",
		"status",
		"lead_name",
		"organization",
		"mobile_no",
		"email",
		"lead_owner",
		"territory",
		"source",
		"industry",
		"lost_reason",
		"lost_notes",
		"converted",
		"creation",
	],
}
TIMELINE_LIMIT = 40
TEXT_LIMIT = 280


def get(doctype: str, name: str) -> dict:
	if doctype not in FIELDS:
		frappe.throw(_("Sales One can show only deals and leads here, not {0}.").format(doctype))
	doc = frappe.get_doc(doctype, name)
	doc.check_permission("read")
	record = {field: doc.get(field) for field in FIELDS[doctype]}
	customer = customer_of_deal(doc)
	owner = record.get(SPEC[doctype]["owner"])
	tasks = frappe.get_list(
		"CRM Task",
		filters={"reference_doctype": doctype, "reference_docname": name, "status": ["in", OPEN_TASK]},
		fields=["name", "title", "status", "priority", "due_date", "assigned_to"],
		order_by="due_date asc",
		limit_page_length=20,
	)
	record.update(
		{
			"doctype": doctype,
			"title": next((doc.get(f) for f in SPEC[doctype]["title"] if doc.get(f)), None) or name,
			"owner_name": frappe.utils.get_fullname(owner) if owner else None,
			"stages": _stage_names(doctype),
			"tasks": tasks,
			"next_task": tasks[0] if tasks else None,
			"timeline": timeline(name),
			"files": _files(doctype, name),
			"products": [
				{"product_name": row.product_name, "qty": row.qty, "amount": row.net_amount or row.amount}
				for row in doc.products
			],
			"products_total": doc.net_total or doc.total,
			"customer": customer,
			# a customer the wizard made stays disabled until the office checks and enables it
			"customer_disabled": bool(customer and frappe.db.get_value("Customer", customer, "disabled")),
			"quotes": _quotes(customer),
			"chat": _chat(doctype, name),
			"can_edit": bool(doc.has_permission("write")),
			"lost_reasons": lost_reasons(),
			"deal": deal_of(name) if doctype == LEAD else None,
		}
	)
	return record


def timeline(name: str) -> list[dict]:
	"""Stage changes, comments, emails, calls, notes and tasks, newest first, in plain words.
	CRM's own activity reader checks that the caller may read the record."""
	from crm.api.activities import get_activities

	activities, calls, notes, tasks, _attachments = get_activities(name)
	items = []
	for a in activities:
		kind = a.get("activity_type")
		data = a.get("data") if isinstance(a.get("data"), dict) else {}
		if kind == "creation":
			items.append(_item("created", "Created", None, a))
		elif kind == "changed" and data.get("field") == "status":
			items.append(_item("stage", f"{data.get('old_value') or '—'} → {data.get('value')}", None, a))
		elif kind == "comment":
			items.append(_item("comment", "Comment", a.get("content"), a))
		elif kind == "communication":
			items.append(_item("email", data.get("subject") or "Email", data.get("content"), a))
	for c in calls:
		title = f"{c.get('type') or 'Call'} call · {c.get('status') or ''}".strip(" ·")
		minutes = round((c.get("duration") or 0) / 60)
		items.append(_item("call", title, f"{minutes} min" if minutes else None, c))
	for n in notes:
		items.append(_item("note", n.get("title") or "Note", n.get("content"), n))
	for t in tasks:
		items.append(_item("task", t.get("title") or "Task", t.get("status"), t))
	items.sort(key=lambda i: str(i["time"] or ""), reverse=True)
	return items[:TIMELINE_LIMIT]


def _item(kind: str, title: str, text, row) -> dict:
	# keep the note's line breaks: <br> and paragraph ends become new lines before the tags go
	text = re.sub(r"<br\s*/?>|</p>", "\n", text, flags=re.I) if text else ""
	text = strip_html(text).strip()
	by = row.get("owner") or row.get("caller")
	return {
		"kind": kind,
		"title": title,
		"text": text[:TEXT_LIMIT],
		"time": str(row.get("creation") or row.get("modified") or ""),
		"by": frappe.utils.get_fullname(by) if by else None,
	}


def _stage_names(doctype: str) -> list[dict]:
	return frappe.get_all(f"{doctype} Status", fields=["name", "type"], order_by="position asc, creation asc")


def _files(doctype: str, name: str) -> list[dict]:
	return frappe.get_list(
		"File",
		filters={"attached_to_doctype": doctype, "attached_to_name": name, "is_folder": 0},
		fields=["name", "file_name", "file_url", "creation"],
		order_by="creation desc",
		limit_page_length=20,
	)


def _quotes(customer: str | None) -> list[dict]:
	"""The customer's ERPNext quotations and sales orders, newest first, when the user may read them."""
	if not customer:
		return []
	rows = []
	if frappe.has_permission("Quotation", "read"):
		for row in frappe.get_list(
			"Quotation",
			filters={"quotation_to": "Customer", "party_name": customer, "docstatus": ["<", 2]},
			fields=[
				"name",
				"status",
				"grand_total",
				"currency",
				"transaction_date",
				"valid_till",
				"docstatus",
			],
			order_by="transaction_date desc",
			limit_page_length=10,
		):
			rows.append({**row, "doctype": "Quotation"})
	if frappe.has_permission("Sales Order", "read"):
		for row in frappe.get_list(
			"Sales Order",
			filters={"customer": customer, "docstatus": ["<", 2]},
			fields=[
				"name",
				"status",
				"grand_total",
				"currency",
				"transaction_date",
				"delivery_date",
				"docstatus",
			],
			order_by="transaction_date desc",
			limit_page_length=10,
		):
			rows.append({**row, "doctype": "Sales Order"})
	rows.sort(key=lambda row: (str(row["transaction_date"]), row["name"]), reverse=True)
	return rows


def _chat(doctype: str, name: str) -> str | None:
	"""The Pranera Connect chat linked to the record, if any. Opening it checks the user's chat access."""
	if "periskope_connector" not in frappe.get_installed_apps():
		return None
	field = {LEAD: "crm_lead", DEAL: "crm_deal"}[doctype]
	chats = frappe.get_all(
		"Periskope Chat", filters={field: name}, pluck="name", order_by="last_message_at desc", limit=1
	)
	return chats[0] if chats else None
