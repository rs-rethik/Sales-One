"""One CRM deal or lead for its Sales One screen: details, next step, timeline, products, quotes and
files."""

import html
import re

import frappe
from frappe import _
from frappe.utils import strip_html

from sales_one import assignment, notes, scope
from sales_one.activity import DEAL, LEAD
from sales_one.attention import SPEC
from sales_one.customer_setup import customer_of_deal
from sales_one.pipeline import OPEN_TASK
from sales_one.stage import deal_of, lost_reasons, stage_names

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
		"job_title",
		"organization",
		"custom_gstin",
		"mobile_no",
		"email",
		"lead_temperature",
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
	doc = scope.doc(doctype, name)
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
			"stages": stage_names(doctype),
			"tasks": tasks,
			"next_task": tasks[0] if tasks else None,
			"timeline": timeline(doctype, name),
			"files": _files(doctype, name),
			"products": _products(doc),
			"products_total": doc.net_total or doc.total,
			"customer": customer,
			# a customer the wizard made stays disabled until the office checks and enables it
			"customer_disabled": bool(customer and frappe.db.get_value("Customer", customer, "disabled")),
			"quotes": _quotes(customer),
			"chat": linked_chat(doctype, name),
			"can_edit": scope.can(doctype, name, "write"),
			# converting and the customer set-up run in CRM's own code: for the owner or an assignee
			"is_mine": scope.get().everything or scope.is_mine(doctype, name),
			"can_reassign": scope.may_reassign(),
			"people": assignment.people(doctype, name),
			"lost_reasons": lost_reasons(),
			"deal": deal_of(name) if doctype == LEAD else None,
		}
	)
	return record


def timeline(doctype: str, name: str) -> list[dict]:
	"""Stage changes, comments, emails, calls, notes and tasks, newest first, in plain words.

	CRM's own activity reader opens a record only for its owner or an assignee. A record the user
	reaches another way (their region, their team) gets Sales One's own reader, which shows the same
	kinds of entries except emails. The caller has already checked the user reaches the record."""
	if not frappe.has_permission(doctype, "read", name):
		return _reached_timeline(doctype, name)
	from crm.api.activities import get_activities

	activities, calls, written, tasks, _attachments = get_activities(name)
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
	for n in written:
		items.append(_note(n))
	for t in tasks:
		items.append(_item("task", t.get("title") or "Task", t.get("status"), t))
	return _latest(items)


def _reached_timeline(doctype: str, name: str) -> list[dict]:
	reference = {"reference_doctype": doctype, "reference_docname": name}
	created = frappe.db.get_value(doctype, name, ["creation", "owner"], as_dict=True)
	items = [_item("created", "Created", None, created)]
	for version in frappe.get_all(
		"Version",
		filters={"ref_doctype": doctype, "docname": name},
		fields=["data", "creation", "owner"],
		order_by="creation desc",
		limit=TIMELINE_LIMIT,
	):
		for field, old, new in (frappe.parse_json(version.data) or {}).get("changed") or []:
			if field == "status":
				items.append(_item("stage", f"{old or '—'} → {new}", None, version))
	for comment in frappe.get_all(
		"Comment",
		filters={
			"reference_doctype": doctype,
			"reference_name": name,
			"comment_type": ["in", ["Comment", "Info"]],
		},
		fields=["content", "creation", "owner"],
		order_by="creation desc",
		limit=TIMELINE_LIMIT,
	):
		items.append(_item("comment", "Comment", comment.content, comment))
	for note in frappe.get_all(
		"FCRM Note",
		filters=reference,
		fields=["name", "title", "content", "creation", "owner"],
		order_by="creation desc",
		limit=TIMELINE_LIMIT,
	):
		items.append(_note(note))
	for task in frappe.get_all(
		"CRM Task", filters=reference, fields=["title", "status", "creation", "owner"], limit=TIMELINE_LIMIT
	):
		items.append(_item("task", task.title or "Task", task.status, task))
	return _latest(items)


def _latest(items: list[dict]) -> list[dict]:
	"""The newest entries, the notes among them with their recording's length (sales_one/notes.py)."""
	items.sort(key=lambda i: str(i["time"] or ""), reverse=True)
	items = items[:TIMELINE_LIMIT]
	lengths = notes.voices([i["note"] for i in items if i.get("note")])
	for item in items:
		if item.get("note") in lengths:
			item["voice"] = lengths[item["note"]]
	return items


def _note(row) -> dict:
	item = _item("note", row.get("title") or "Note", row.get("content"), row, notes.TEXT_LIMIT)
	item["note"] = str(row.get("name"))
	item["title"] = notes.own_title(item["title"], item["text"])
	return item


def _item(kind: str, title: str, text, row, limit: int = TEXT_LIMIT) -> dict:
	# keep the note's line breaks: <br> and paragraph ends become new lines before the tags go
	text = re.sub(r"<br\s*/?>|</p>", "\n", text, flags=re.I) if text else ""
	# the app shows it as plain text, so entities (&amp;, &lt;) go back to the characters they stand for
	text = html.unescape(strip_html(text)).strip()
	by = row.get("owner") or row.get("caller")
	return {
		"kind": kind,
		"title": title,
		"text": text[:limit],
		"time": str(row.get("creation") or row.get("modified") or ""),
		"by": frappe.utils.get_fullname(by) if by else None,
	}


def _products(doc) -> list[dict]:
	"""The record's products with their ERPNext item: its code, its commercial name (Pranera's own Item
	field, where the site has it) and its unit, then the quantity, rate and amount saved on the record."""
	links = {row.product_code for row in doc.products if row.product_code}
	codes = (
		dict(
			frappe.get_all(
				"CRM Product",
				filters={"name": ["in", list(links)]},
				fields=["name", "product_code"],
				as_list=True,
			)
		)
		if links
		else {}
	)
	fields = ["name", "stock_uom"]
	if frappe.get_meta("Item").has_field("commercial_name"):
		fields.append("commercial_name")
	items = (
		{
			row.name: row
			for row in frappe.get_all(
				"Item", filters={"name": ["in", list(set(codes.values()))]}, fields=fields
			)
		}
		if codes
		else {}
	)
	rows = []
	for row in doc.products:
		code = codes.get(row.product_code)
		item = items.get(code) or frappe._dict()
		rows.append(
			{
				"item_code": code,
				"commercial_name": item.get("commercial_name"),
				"product_name": row.product_name,
				"uom": item.get("stock_uom"),
				"qty": row.qty,
				"rate": row.rate,
				"amount": row.net_amount or row.amount,
			}
		)
	return rows


def _files(doctype: str, name: str) -> list[dict]:
	filters = {"attached_to_doctype": doctype, "attached_to_name": name, "is_folder": 0}
	# File's permission rule reads the user's shares of each doctype they can't open, about 70 queries,
	# and most records have no file: look for one first. The user's own list decides what they see.
	if not frappe.db.exists("File", filters):
		return []
	return frappe.get_list(
		"File",
		filters=filters,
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


def linked_chat(doctype: str, name: str) -> str | None:
	"""The Pranera Connect chat linked to the record, if any. Opening it checks the user's chat access."""
	if "periskope_connector" not in frappe.get_installed_apps():
		return None
	field = {LEAD: "crm_lead", DEAL: "crm_deal"}[doctype]
	chats = frappe.get_all(
		"Periskope Chat", filters={field: name}, pluck="name", order_by="last_message_at desc", limit=1
	)
	return chats[0] if chats else None
