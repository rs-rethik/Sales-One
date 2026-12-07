"""Chat API for the Sales One app. The work is in sales_one/chat.py.

Opening a chat, its messages and sending a reply call Pranera Connect's own API from the app, which
checks the user's numbers itself.
"""

import frappe

from sales_one import access
from sales_one import chat as chats


@frappe.whitelist(methods=["GET"])
def get_chats(
	number: str | None = None,
	tag: str | None = None,
	unread: int = 0,
	start: int = 0,
) -> dict:
	_require()
	return chats.chats(chats.filters_for(number, tag, bool(unread)), start)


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
def get_counts(number: str | None = None) -> dict:
	_require()
	return chats.counts(number)


@frappe.whitelist(methods=["GET"])
def get_inboxes() -> list[dict]:
	_require()
	return chats.inboxes()


def _require():
	access.require_user()
	chats.require_inbox()
	from periskope_connector.access import require_inbox_user

	require_inbox_user()
