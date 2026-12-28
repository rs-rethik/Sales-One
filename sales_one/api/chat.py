"""Chat API for the Sales One app. The work is in sales_one/chat.py.

Opening a chat, its messages and sending a reply call Pranera Connect's own API from the app, which
checks the user's numbers itself.
"""

import frappe
from frappe.rate_limiter import rate_limit

from sales_one import access, suggest
from sales_one import chat as chats


@frappe.whitelist(methods=["GET"])
def get_chats(
	number: str | None = None,
	tag: str | None = None,
	unread: int = 0,
	start: int = 0,
	search: str | None = None,
) -> dict:
	_require()
	return chats.chats(chats.filters_for(number, tag, bool(unread), search), start)


@frappe.whitelist(methods=["GET"])
def get_chat(chat: str) -> dict:
	"""One chat as the list shows it, after a live update."""
	_require()
	return chats.one(chat)


@frappe.whitelist(methods=["GET"])
def get_chat_info(chat: str) -> dict:
	"""The chat's info screen: the contact, the lead or deal, tags, photos and documents."""
	_require()
	return chats.info(chat)


@frappe.whitelist(methods=["GET"])
def get_chat_panel(chat: str) -> dict:
	"""The laptop's panel beside a chat: its info, open tasks and the deal's customer."""
	_require()
	return chats.panel(chat)


@frappe.whitelist(methods=["GET"])
def get_counts(number: str | None = None) -> dict:
	_require()
	return chats.counts(number)


@frappe.whitelist(methods=["GET"])
def get_inboxes() -> list[dict]:
	_require()
	return chats.inboxes()


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=suggest.PER_MINUTE, seconds=60)
def suggest_replies(chat: str) -> list[str]:
	"""Up to three AI replies to the customer's last messages, for the user to edit and send."""
	_require()
	return suggest.for_chat(chat)


def _require():
	access.require_user()
	chats.require_inbox()
	from periskope_connector.access import require_inbox_user

	require_inbox_user()
