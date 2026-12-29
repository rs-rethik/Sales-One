"""The Chat screen: Pranera Connect's WhatsApp chats inside Sales One.

Pranera Connect (periskope_connector) owns the chats, who may see which number, and how a reply is
sent. Its own API does that work and checks access. This module adds what Sales One's list shows on
top of it: the number of unread messages in each chat, the filter chips' counts and the inboxes.
"""

import frappe
from frappe.query_builder import Order
from frappe.query_builder.functions import Coalesce, Count

CHAT = "Periskope Chat"
MESSAGE = "Periskope Message"
PAGE = 50
# The tags the list offers as chips (Periskope Tag names), in the design's order.
CHIP_TAGS = ("stock_enquiry", "price_enquiry", "order_status")
# Open and pending chats. Internal (team) groups stay in Pranera Connect.
BASE_FILTERS = {"status": "active", "internal": 0}
PICTURES = ("image", "video")
FILES_SHOWN = 9
RECORD_KEYS = ("doctype", "name", "title", "status", "owner_name", "value", "currency", "hidden")


def installed() -> bool:
	return "periskope_connector" in frappe.get_installed_apps()


def has_inbox() -> bool:
	"""Pranera Connect's chats show in Sales One when that app is installed and the user may use it."""
	if not installed():
		return False
	from periskope_connector.access import can_use_inbox

	return can_use_inbox()


def require_inbox():
	if not installed():
		frappe.throw(frappe._("Chats need Pranera Connect, which isn't installed on this site."))


def filters_for(
	number: str | None = None, tag: str | None = None, unread: bool = False, search: str | None = None
) -> dict:
	"""Pranera Connect's chat filters for the list's choices. Only these keys go through."""
	filters = dict(BASE_FILTERS)
	if number:
		filters["number"] = number
	if tag:
		filters["tag"] = tag
	if unread:
		filters["unread"] = 1
	if search and search.strip():
		filters["search"] = search.strip()
	return filters


def chats(filters: dict, start: int = 0, limit: int = PAGE) -> dict:
	"""A page of chats, newest first, each with ``unread_count``."""
	from periskope_connector.api import inbox

	result = inbox.get_chats(filters, start=start, page_length=limit)
	unread = unread_counts([row.name for row in result["chats"] if row.unread])
	for row in result["chats"]:
		row.unread_count = unread.get(row.name, 0)
	return result


def one(name: str) -> dict:
	"""One chat with its ``unread_count``. Pranera Connect checks that the user may open it."""
	from periskope_connector.api import inbox

	row = inbox.get_chat(name)
	row.unread_count = unread_counts([name]).get(name, 0) if row.unread else 0
	return row


def info(name: str) -> dict:
	"""What the chat's info screen shows: the chat, its lead or deal, the AI's tags, the same contact
	on our other numbers, and the latest photos, videos and documents."""
	from periskope_connector.api import crm_panel

	row = one(name)  # checks that the user may open the chat
	context = crm_panel.get_context(name)
	record = context.get("record")
	if record and not record.get("hidden"):
		# the info screen shows a summary; notes and tasks are on the lead or deal's own page
		record = {key: record.get(key) for key in RECORD_KEYS}
	return {
		"chat": row,
		"record": record,
		"tags": context.get("tags") or [],
		"other_chats": context.get("other_chats") or [],
		**media(name),
	}


def panel(name: str) -> dict:
	"""What a laptop shows beside an open chat: ``info`` with the lead or deal's open tasks, and the
	deal's customer (GSTIN, dues, contacts) when the user may read it."""
	from periskope_connector.api import crm_panel

	from sales_one import deal_capture

	result = info(name)
	result["tasks"], result["customer"] = [], None
	record = result["record"]
	if not record or record.get("hidden"):
		return result
	result["tasks"] = crm_panel._tasks(record["doctype"], record["name"])
	field = deal_capture.CUSTOMER_FIELD
	if record["doctype"] != deal_capture.DEAL or not frappe.get_meta(deal_capture.DEAL).has_field(field):
		return result
	customer = frappe.db.get_value(deal_capture.DEAL, record["name"], field)
	if customer and frappe.has_permission("Customer", "read", customer):
		result["customer"] = deal_capture.customer(customer)
	return result


def media(name: str) -> dict:
	"""The chat's latest photos and videos, and its latest documents, with how many there are."""
	message = frappe.qb.DocType(MESSAGE)
	has_file = _has_file(message, [name])
	return {
		"media": _files(message, has_file & message.message_type.isin(PICTURES)),
		"media_count": _count(message, has_file & message.message_type.isin(PICTURES)),
		"docs": _files(message, has_file & (message.message_type == "document")),
		"docs_count": _count(message, has_file & (message.message_type == "document")),
	}


def counts(number: str | None = None) -> dict:
	"""How many chats each chip finds, for the inbox chosen (or all of them)."""
	return {
		"all": _total(filters_for(number)),
		"unread": _total(filters_for(number, unread=True)),
		"tags": {tag: _total(filters_for(number, tag=tag)) for tag in CHIP_TAGS},
	}


def inboxes() -> list[dict]:
	"""The WhatsApp numbers whose chats the user may work, for the "All inboxes" menu."""
	from periskope_connector import access, numbers

	allowed = access.allowed_numbers()
	return [
		{"name": row.name, "label": row.display_name or row.number, "source": row.source or "Periskope"}
		for row in numbers.all_numbers()
		if allowed is None or row.name in allowed
	]


def unread_counts(names: list[str]) -> dict:
	"""{chat: customer messages after the chat was last read}, in one query."""
	if not names:
		return {}
	message = frappe.qb.DocType(MESSAGE)
	chat = frappe.qb.DocType(CHAT)
	rows = (
		frappe.qb.from_(message)
		.join(chat)
		.on(chat.name == message.periskope_chat)
		.select(message.periskope_chat, Count("*"))
		.where(
			message.periskope_chat.isin(names)
			& (message.direction == "Incoming")
			& (chat.read_at.isnull() | (message.message_timestamp > chat.read_at))
		)
		.groupby(message.periskope_chat)
	).run()
	return dict(rows)


def _total(filters: dict) -> int:
	from periskope_connector.api import inbox

	return inbox.get_chats(filters, page_length=1)["total"]


def files(names: list[str], limit: int) -> tuple[list[dict], int]:
	"""The latest photos, videos and documents of these chats, and how many there are in all. The caller
	has checked that the user may open the chats."""
	message = frappe.qb.DocType(MESSAGE)
	condition = _has_file(message, names) & message.message_type.isin((*PICTURES, "document"))
	return _files(message, condition, limit), _count(message, condition)


def _has_file(message, names: list[str]):
	return (
		message.periskope_chat.isin(names)
		& (message.is_deleted == 0)
		& (message.media_path.like("http%") | (Coalesce(message.attachment_file, "") != ""))
	)


def _files(message, condition, limit: int = FILES_SHOWN) -> list[dict]:
	return (
		frappe.qb.from_(message)
		.select(
			message.name,
			message.message_type,
			message.media_filename,
			message.media_size,
			message.message_timestamp,
		)
		.where(condition)
		.orderby(message.message_timestamp, order=Order.desc)
		.limit(limit)
	).run(as_dict=True)


def _count(message, condition) -> int:
	return (frappe.qb.from_(message).select(Count("*")).where(condition)).run()[0][0]
