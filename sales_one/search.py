"""One search for the whole app: leads, deals, customers, items, chats and email, a few of each.

Leads and deals come through sales_one/scope.py (the user's own, their region's, their team's);
customers and items are read with get_list. Chats come from Pranera Connect's own search, which
checks the user's numbers, and email from the mailboxes shared with the user. Kinds the user can't
read are left out.
"""

import frappe
from frappe.query_builder import Criterion

from sales_one import chat, mail, scope
from sales_one.customers import gstin_fields

PER_KIND = 5
KINDS = [
	# (key, doctype, fields searched, fields returned, extra filters)
	(
		"deals",
		"CRM Deal",
		["name", "organization", "lead_name", "mobile_no"],
		["name", "organization", "lead_name", "status"],
		{},
	),
	(
		"leads",
		"CRM Lead",
		["name", "lead_name", "organization", "mobile_no"],
		["name", "lead_name", "organization", "status"],
		{"converted": 0},
	),
	(
		"customers",
		"Customer",
		["name", "customer_name", "mobile_no"],
		["name", "customer_name", "territory"],
		{"disabled": 0},
	),
	(
		"items",
		"Item",
		["name", "item_name"],
		["name", "item_name", "item_group"],
		{"disabled": 0, "is_stock_item": 1, "has_variants": 0},
	),
]


def everything(text: str) -> dict:
	words = [w.replace("%", "") for w in (text or "").split() if w.replace("%", "")]
	if not words:
		return {key: [] for key in (*[k for k, *_ in KINDS], "chats", "mails")}
	pattern = f"%{'%'.join(words)}%"
	result = _messages(" ".join(words))
	for key, doctype, searched, fields, filters in KINDS:
		if not frappe.has_permission(doctype, "read"):
			result[key] = []
			continue
		if doctype in scope.OWNER:
			result[key] = _reached(doctype, searched, fields, filters, pattern)
			continue
		if key == "customers":
			searched = [*searched, *gstin_fields()]
		result[key] = frappe.get_list(
			doctype,
			filters=filters,
			or_filters={f: ["like", pattern] for f in searched},
			fields=fields,
			order_by="modified desc",
			limit_page_length=PER_KIND,
		)
	return result


def _messages(text: str) -> dict:
	"""The WhatsApp chats and email threads that match, for a user who has them."""
	found = {"chats": [], "mails": []}
	if chat.has_inbox():
		filters = {**chat.BASE_FILTERS, "search": text}
		found["chats"] = chat.chats(filters, limit=PER_KIND)["chats"]
	if mail.has_mail():
		found["mails"] = mail.threads(search=text, limit=PER_KIND)["threads"]
	return found


def _reached(doctype: str, searched: list, fields: list, filters: dict, pattern: str, limit=PER_KIND):
	found, table = scope.query(doctype, fields)
	for field, value in filters.items():
		found = found.where(table[field] == value)
	found = found.where(Criterion.any([table[field].like(pattern) for field in searched]))
	return found.orderby(table.modified, order=frappe.qb.desc).limit(limit).run(as_dict=True)


def by_mobile(mobile: str) -> list[dict]:
	"""Leads and deals with this mobile number (last 10 digits), so a new lead isn't made twice."""
	digits = "".join(c for c in (mobile or "") if c.isdigit())[-10:]
	if len(digits) < 10:
		return []
	# numbers are saved as typed ("+91 98430 12345"): match the digits with anything between them
	pattern = "%" + "%".join(digits)
	found = []
	for doctype, title in (("CRM Deal", "organization"), ("CRM Lead", "lead_name")):
		if not frappe.has_permission(doctype, "read"):
			continue
		for row in _reached(doctype, ["mobile_no"], ["name", "status", title], {}, pattern):
			found.append(
				{
					"doctype": doctype,
					"name": row.name,
					"status": row.status,
					"title": row.get(title) or row.name,
				}
			)
	return found
