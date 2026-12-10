"""Email API for Sales One's Chat. The work is in sales_one/mail.py and mail_send.py.
Who reads which mailbox is set in Sales One Settings, in Desk.

Every call checks Sales One access, then the user's mailboxes.
"""

import frappe
from frappe.rate_limiter import rate_limit

from sales_one import access, mail_send, suggest
from sales_one import mail as mails


@frappe.whitelist(methods=["GET"])
def get_mailboxes() -> list[dict]:
	access.require_user()
	return mails.mailboxes()


@frappe.whitelist(methods=["GET"])
def get_threads(
	account: str | None = None, unread: int = 0, search: str | None = None, start: int = 0
) -> dict:
	access.require_user()
	return mails.threads(account, bool(unread), search, start)


@frappe.whitelist(methods=["GET"])
def get_counts() -> dict:
	access.require_user()
	return mails.counts()


@frappe.whitelist(methods=["GET"])
def get_thread(thread: str) -> dict:
	access.require_user()
	return mails.thread(thread)


@frappe.whitelist(methods=["POST"])
def mark_seen(thread: str) -> None:
	access.require_user()
	mails.mark_seen(thread)


@frappe.whitelist(methods=["POST"])
def reply(
	thread: str,
	text: str = "",
	reply_all: int = 0,
	files: list[str] | None = None,
	mail: str | None = None,
) -> dict:
	"""Answer the thread's last mail or, with `mail`, an earlier one in it."""
	access.require_user()
	return mail_send.reply(thread, text, bool(reply_all), files, mail=mail)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=20, seconds=60)
def send_new(
	account: str,
	to: str,
	subject: str,
	text: str = "",
	cc: str | None = None,
	files: list[str] | None = None,
	doctype: str | None = None,
	name: str | None = None,
) -> dict:
	"""A new email from one of the user's mailboxes, kept on the lead or deal it is about, if any.
	Returns its thread."""
	access.require_user()
	return mail_send.compose(account, to, subject, text, cc, files, (doctype, name) if doctype else None)


@frappe.whitelist(methods=["GET"])
def attachment(file: str):
	access.require_user()
	mails.attachment(file)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=suggest.PER_MINUTE, seconds=60)
def suggest_replies(thread: str) -> list[str]:
	"""Up to three AI replies to the customer's last email, for the user to edit and send."""
	access.require_user()
	return suggest.for_mail(thread)
