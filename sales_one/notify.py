"""What Sales One tells its users about: a lead or deal assigned to them, one given to them by someone
else, and a new WhatsApp message on a lead or deal they own.

The document hooks only queue a job. The job checks that the user still has access to Sales One and to
the record, and that they want this kind of notification. It then writes a Sales One Notification (the
app's notification list reads these) and sends it to the user's phones (sales_one/push.py).

On the lock screen a notification shows what happened and the customer's name. It never carries a phone
number, an amount or the text of a message."""

from urllib.parse import urlencode

import frappe
from frappe import _
from frappe.query_builder.functions import Count, Sum
from frappe.utils import add_to_date, cint, now_datetime

from sales_one import access, push, scope

NOTIFICATION = "Sales One Notification"
SETTING = "Sales One Notification Setting"
MESSAGE = "Periskope Message"
CHAT = "Periskope Chat"
NEW_MESSAGE = "new_message"
REASSIGNED = "reassigned"
ASSIGNED = {scope.LEAD: "lead_assigned", scope.DEAL: "deal_assigned"}
KINDS = (*ASSIGNED.values(), REASSIGNED, NEW_MESSAGE)
# a colour the user waited on has stock again (sales_one/stock_alerts.py): the user asked for it, so it
# has no on/off choice of its own, and it shows in the app's bell only (phones come later)
BACK_IN_STOCK = "back_in_stock"
STOCK_ALERT = "Sales One Stock Alert"
ROUTES = {scope.LEAD: "lead", scope.DEAL: "deal"}
LIST_URL = "/sales/notifications"
# the same record assigned to the same person twice in this time is one event (an owner change also
# makes an assignment)
SAME_EVENT_SECONDS = 120
# more assignments than this within a minute show as one line on the lock screen
BURST = 3
BURST_SECONDS = 60
# a new message buzzes the phone again only after this long; until then it updates the one on screen
MESSAGE_QUIET_SECONDS = 30
KEEP_DAYS = 30
PAGE = 30


# ---- document hooks: light, they only queue ----


def on_record_update(doc, method=None):
	"""CRM Lead and CRM Deal ``on_update``, which also runs after an insert: the owner was set or changed."""
	field = scope.OWNER[doc.doctype]
	owner = doc.get(field)
	if not owner or owner == frappe.session.user:
		return
	before = doc.get_doc_before_save()
	previous = before.get(field) if before else None
	if previous != owner:
		_queue(REASSIGNED if previous else ASSIGNED[doc.doctype], doc.doctype, doc.name, owner)


def on_todo(doc, method=None):
	"""ToDo ``after_insert``: someone was assigned to a lead or deal without becoming its owner."""
	if doc.reference_type not in ASSIGNED or not doc.reference_name or doc.status != "Open":
		return
	if doc.allocated_to and doc.allocated_to != frappe.session.user:
		_queue(ASSIGNED[doc.reference_type], doc.reference_type, doc.reference_name, doc.allocated_to, True)


def on_message(doc, method=None):
	"""Periskope Message ``after_insert``: a customer wrote on WhatsApp."""
	if doc.direction != "Incoming" or doc.get("is_group") or doc.get("is_deleted"):
		return
	frappe.enqueue(
		"sales_one.notify.deliver_message", message=doc.name, queue="short", enqueue_after_commit=True
	)


def _queue(kind: str, doctype: str, name: str, user: str, from_todo: bool = False):
	frappe.enqueue(
		"sales_one.notify.deliver",
		kind=kind,
		doctype=doctype,
		name=name,
		user=user,
		from_todo=from_todo,
		queue="short",
		enqueue_after_commit=True,
	)


# ---- background jobs ----


def deliver(kind: str, doctype: str, name: str, user: str, from_todo: bool = False) -> str | None:
	"""Tell the user about a lead or deal that is now theirs. Returns the notification, or None."""
	if not _may_tell(user, kind, doctype, name):
		return None
	# an owner change has its own notification (on_record_update): the assignment it makes is not a second one
	if from_todo and frappe.db.get_value(doctype, name, scope.OWNER[doctype]) == user:
		return None
	since = add_to_date(now_datetime(), seconds=-SAME_EVENT_SECONDS)
	same = {"user": user, "reference_doctype": doctype, "reference_name": name, "kind": ["!=", NEW_MESSAGE]}
	if frappe.db.exists(NOTIFICATION, {**same, "creation": [">", since]}):
		return None
	row = _insert(user, kind, doctype, name)
	_record_push(row, push.send_push(user, _assignment_payload(row)) if _wants_phone(user) else None)
	return row.name


def deliver_message(message: str) -> str | None:
	"""Tell the owner of the message's lead or deal. Unread messages of one record share a notification."""
	doctype, name = _record_of_message(message)
	if not name:
		return None
	user = frappe.db.get_value(doctype, name, scope.OWNER[doctype])
	if not user or not _may_tell(user, NEW_MESSAGE, doctype, name):
		return None
	unread = {
		"user": user,
		"reference_doctype": doctype,
		"reference_name": name,
		"kind": NEW_MESSAGE,
		"is_read": 0,
	}
	existing = frappe.db.get_value(NOTIFICATION, unread, "name")
	if existing:
		row = frappe.get_doc(NOTIFICATION, existing)
		row.times = cint(row.times) + 1
		# the app's own record of what it told the user: nobody edits it in Desk
		row.save(ignore_permissions=True)
	else:
		row = _insert(user, NEW_MESSAGE, doctype, name)
	_record_push(row, push.send_push(user, _message_payload(user, row)) if _wants_phone(user) else None)
	return row.name


def back_in_stock(user: str, alert: str, line: str, message: str) -> str:
	"""Tell the user that a colour they waited on has stock again: "MARS 200 · FRENCH WINE" over
	"Back in stock. 800 Kg available."."""
	row = frappe.get_doc(
		{
			"doctype": NOTIFICATION,
			"user": user,
			"kind": BACK_IN_STOCK,
			"title": message[:140],
			"customer": line[:140],
			"reference_doctype": STOCK_ALERT,
			"reference_name": alert,
			"times": 1,
		}
	)
	# the app's own record of what it told the user: nobody creates it in Desk
	row.insert(ignore_permissions=True)
	row.db_set(
		{"push_status": "Skipped", "devices": 0, "push_detail": "Shown in the app only"},
		update_modified=False,
	)
	return row.name


def _record_of_message(message: str) -> tuple[str | None, str | None]:
	"""The deal or lead a WhatsApp message belongs to: its own link, or its chat's while the message
	is not linked yet."""
	row = frappe.db.get_value(MESSAGE, message, ["crm_deal", "crm_lead", "periskope_chat"], as_dict=True)
	if not row:
		return None, None
	if not (row.crm_deal or row.crm_lead) and row.periskope_chat:
		row = frappe.db.get_value(CHAT, row.periskope_chat, ["crm_deal", "crm_lead"], as_dict=True) or row
	if row.crm_deal:
		return scope.DEAL, row.crm_deal
	return (scope.LEAD, row.crm_lead) if row.crm_lead else (None, None)


def _may_tell(user: str, kind: str, doctype: str, name: str) -> bool:
	"""Whether this user should hear about this record: they still use Sales One, they still reach the
	record, and they left this kind of notification on."""
	if not frappe.db.get_value("User", user, "enabled") or not access.can_use(user):
		return False
	return bool(settings(user)[kind]) and scope.can(doctype, name, "read", user=user)


def _insert(user: str, kind: str, doctype: str, name: str):
	row = frappe.get_doc(
		{
			"doctype": NOTIFICATION,
			"user": user,
			"kind": kind,
			"title": title_of(kind, doctype),
			"customer": customer_of(doctype, name),
			"reference_doctype": doctype,
			"reference_name": name,
			"times": 1,
		}
	)
	# the app's own record of what it told the user: nobody creates it in Desk
	return row.insert(ignore_permissions=True)


def _record_push(row, result):
	values = (
		{"push_status": result.status, "devices": result.devices, "push_detail": result.detail}
		if result
		else {"push_status": "Skipped", "devices": 0, "push_detail": "Phone notifications are off"}
	)
	row.db_set(values, update_modified=False)


def title_of(kind: str, doctype: str) -> str:
	if kind == NEW_MESSAGE:
		return _("New message")
	if kind == REASSIGNED:
		return _("Deal given to you") if doctype == scope.DEAL else _("Lead given to you")
	return _("New deal assigned") if doctype == scope.DEAL else _("New lead assigned")


def customer_of(doctype: str, name: str) -> str:
	"""The name to show for the record: its organisation, else the person."""
	fields = ["organization", "lead_name"] if doctype == scope.LEAD else ["organization"]
	row = frappe.db.get_value(doctype, name, fields, as_dict=True) or {}
	return (row.get("organization") or row.get("lead_name") or name)[:140]


def url_of(doctype: str, name: str, line: str | None = None) -> str:
	"""Where a notification opens. A stock alert's line ("FABRIC · COLOUR", kept on the notification) is
	searched again on the Stock page, with today's numbers."""
	if doctype == STOCK_ALERT:
		return "/sales/stock?" + urlencode({"q": (line or "").replace(" · ", " ")})
	return f"/sales/{ROUTES[doctype]}/{name}"


def _assignment_payload(row) -> dict:
	"""What the phone shows for an assignment. A burst of them shows as one line."""
	since = add_to_date(now_datetime(), seconds=-BURST_SECONDS)
	recent = frappe.db.count(
		NOTIFICATION,
		{"user": row.user, "kind": ["!=", NEW_MESSAGE], "is_read": 0, "creation": [">", since]},
	)
	if recent > BURST:
		return {
			"title": _("{0} leads and deals assigned to you").format(recent),
			"body": _("Open Sales One to see them."),
			"tag": "assigned",
			"url": LIST_URL,
			"renotify": False,
		}
	return {
		"id": row.name,
		"title": row.title,
		"body": row.customer,
		"tag": f"{row.reference_doctype}:{row.reference_name}",
		"url": url_of(row.reference_doctype, row.reference_name, row.customer),
		"renotify": True,
	}


def _message_payload(user: str, row) -> dict:
	"""One line for every unread message: "5 new messages from 3 customers", or the one customer."""
	table = frappe.qb.DocType(NOTIFICATION)
	found = (
		frappe.qb.from_(table)
		.select(Sum(table.times).as_("messages"), Count(table.name).as_("customers"))
		.where((table.user == user) & (table.kind == NEW_MESSAGE) & (table.is_read == 0))
	).run(as_dict=True)[0]
	messages, customers = cint(found.messages) or 1, cint(found.customers) or 1
	quiet_key = f"sales_one_message_push:{user}"
	renotify = not frappe.cache.get_value(quiet_key, expires=True)
	frappe.cache.set_value(quiet_key, 1, expires_in_sec=MESSAGE_QUIET_SECONDS)
	payload = {"tag": "messages", "renotify": renotify}
	if customers > 1:
		title = _("{0} new messages from {1} customers").format(messages, customers)
		return {**payload, "title": title, "body": _("Open Sales One to read them."), "url": LIST_URL}
	title = _("New message") if messages == 1 else _("{0} new messages").format(messages)
	return {
		**payload,
		"id": row.name,
		"title": title,
		"body": row.customer,
		"url": url_of(row.reference_doctype, row.reference_name, row.customer),
	}


# ---- the user's choices ----


def settings(user: str) -> frappe._dict:
	"""The user's choices. Until they change one: every kind on, phone notifications off."""
	row = frappe.db.get_value(SETTING, user, ["phone_notifications", *KINDS], as_dict=True)
	return row or frappe._dict(phone_notifications=0, **dict.fromkeys(KINDS, 1))


def save_settings(user: str, changes: dict) -> frappe._dict:
	allowed = {
		key: cint(bool(value)) for key, value in changes.items() if key in ("phone_notifications", *KINDS)
	}
	if frappe.db.exists(SETTING, user):
		row = frappe.get_doc(SETTING, user)
	else:
		row = frappe.get_doc({"doctype": SETTING, "user": user})
	row.update(allowed)
	# the user's own choices, saved from the app: they have no Desk access to this record
	row.save(ignore_permissions=True)
	return settings(user)


def _wants_phone(user: str) -> bool:
	return bool(settings(user).phone_notifications)


# ---- the app's notification list ----


def rows(user: str, start: int = 0) -> dict:
	found = frappe.get_all(
		NOTIFICATION,
		filters={"user": user},
		fields=[
			"name",
			"kind",
			"title",
			"customer",
			"times",
			"is_read",
			"reference_doctype",
			"reference_name",
			"modified",
		],
		order_by="modified desc",
		limit_start=max(cint(start), 0),
		limit_page_length=PAGE + 1,
	)
	for row in found:
		# the record page checks access again: a record taken away since then lists but doesn't open
		row.url = url_of(row.reference_doctype, row.reference_name, row.customer)
	return {"rows": found[:PAGE], "more": len(found) > PAGE, "unread": unread(user)}


def unread(user: str) -> int:
	return frappe.db.count(NOTIFICATION, {"user": user, "is_read": 0})


def newest_unread(user: str, limit: int = 5) -> list[dict]:
	found = frappe.get_all(
		NOTIFICATION,
		filters={"user": user, "is_read": 0},
		fields=[
			"name",
			"kind",
			"title",
			"customer",
			"times",
			"reference_doctype",
			"reference_name",
			"modified",
		],
		order_by="modified desc",
		limit_page_length=limit,
	)
	for row in found:
		row.url = url_of(row.reference_doctype, row.reference_name, row.customer)
	return found


def mark_read(user: str, name: str | None = None, record: tuple[str, str] | None = None) -> int:
	"""Mark the user's notifications read: one by name, those of one record, or all of them."""
	table = frappe.qb.DocType(NOTIFICATION)
	change = frappe.qb.update(table).set(table.is_read, 1).where((table.user == user) & (table.is_read == 0))
	if name:
		change = change.where(table.name == name)
	if record:
		change = change.where((table.reference_doctype == record[0]) & (table.reference_name == record[1]))
	change.run()
	return unread(user)


def send_test(user: str) -> frappe._dict:
	"""A notification to the user's own devices, to check that this phone receives them."""
	return push.send_push(
		user,
		{
			"title": _("Phone notifications are on"),
			"body": _("Sales One will tell you here about new leads, deals and messages."),
			"tag": "test",
			"url": LIST_URL,
			"renotify": True,
		},
	)


def delete_old():
	"""Daily: notifications older than a month go."""
	frappe.db.delete(NOTIFICATION, {"creation": ["<", add_to_date(now_datetime(), days=-KEEP_DAYS)]})
