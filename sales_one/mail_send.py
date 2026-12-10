"""Replying to a thread in Sales One's Chat, from the mailbox it is in (sales_one/mail.py)."""

from html import escape

import frappe
from frappe import _
from frappe.utils import split_emails

from sales_one.mail import COMM, THREAD, accounts_of, clean_subject, thread_mails
from sales_one.mail_threads import tell


def reply(
	name: str,
	text: str,
	reply_all: bool = False,
	files: list[str] | None = None,
	mail: str | None = None,
) -> dict:
	"""Answer a thread from the mailbox it is in. The reply joins the thread and keeps its record.

	It answers the thread's last mail or, with `mail`, an earlier one in it: that mail's people get it.
	"""
	from frappe.core.doctype.communication.email import _make

	if not (text or "").strip() and not files:
		frappe.throw(_("Write a reply or attach a file."))
	last = _answered(thread_mails(name), mail)
	account = frappe.db.get_value(
		"Email Account", last.email_account, ["email_id", "enable_outgoing"], as_dict=True
	)
	if not account or not account.enable_outgoing:
		frappe.throw(_("The mailbox {0} can't send mail.").format(last.email_account))
	to, cc = reply_addresses(last, account.email_id, reply_all)
	if not to:
		frappe.throw(_("This email has no address to reply to."))
	# _make skips Communication permissions on purpose: access here is the mailbox, checked above
	made = _make(
		doctype=last.reference_doctype,
		name=last.reference_name,
		content=_html(text),
		subject=f"Re: {clean_subject(last.subject)}",
		sender=account.email_id,
		sender_full_name=frappe.utils.get_fullname(frappe.session.user),
		recipients=to,
		cc=cc,
		send_email=True,
		attachments=_own_files(files),
		in_reply_to=last.name,
	)
	# Frappe sets no account on a mail it sends; the reply belongs to this mailbox and thread
	frappe.db.set_value(
		COMM, made["name"], {"email_account": last.email_account, THREAD: name}, update_modified=False
	)
	tell(last.email_account, name)
	return {"name": made["name"]}


def compose(
	account: str,
	to: str,
	subject: str,
	text: str = "",
	cc: str | None = None,
	files: list[str] | None = None,
	record: tuple[str, str] | None = None,
) -> dict:
	"""Write a new email from one of the user's mailboxes. It starts its own thread; with `record`
	(a lead or deal the user reaches) the mail is kept on that record's timeline."""
	from frappe.core.doctype.communication.email import _make

	if account not in accounts_of():
		frappe.throw(_("You can't send from the mailbox {0}.").format(account), frappe.PermissionError)
	sender = frappe.db.get_value("Email Account", account, ["email_id", "enable_outgoing"], as_dict=True)
	if not sender or not sender.enable_outgoing:
		frappe.throw(_("The mailbox {0} can't send mail.").format(account))
	recipients, copies = _addresses(to), _addresses(cc)
	if not recipients:
		frappe.throw(_("Add who the email is to."))
	subject = (subject or "").strip()
	if not subject:
		frappe.throw(_("Add a subject."))
	if not (text or "").strip() and not files:
		frappe.throw(_("Write the email or attach a file."))
	doctype, name = record or (None, None)
	if doctype:
		_check_record(doctype, name)
	# _make skips Communication permissions on purpose: access here is the mailbox, checked above
	made = _make(
		doctype=doctype,
		name=name,
		content=_html(text),
		subject=subject,
		sender=sender.email_id,
		sender_full_name=frappe.utils.get_fullname(frappe.session.user),
		recipients=recipients,
		cc=copies,
		send_email=True,
		attachments=_own_files(files),
	)
	# Frappe sets no account on a mail it sends; this one belongs to the mailbox, in a thread of its own
	frappe.db.set_value(
		COMM, made["name"], {"email_account": account, THREAD: made["name"]}, update_modified=False
	)
	tell(account, made["name"])
	return {"thread": made["name"]}


def _addresses(value: str | None) -> list[str]:
	"""Typed addresses, each checked: "a@x.com, b@y.com" or one per line."""
	addresses = _unique(split_emails((value or "").replace("\n", ",")))
	for address in addresses:
		frappe.utils.validate_email_address(address, throw=True)
	return addresses


def _check_record(doctype: str, name: str):
	from sales_one import scope

	if doctype not in ("CRM Lead", "CRM Deal") or not name:
		frappe.throw(_("An email can be kept on a lead or a deal, not on {0}.").format(doctype))
	scope.check_access(doctype, name, "read")


def _answered(mails: list[dict], mail: str | None) -> dict:
	"""The mail a reply answers: the last one, or the named one if it is in this thread."""
	if not mail:
		return mails[-1]
	for row in mails:
		if row.name == mail:
			return row
	frappe.throw(_("That email isn't in this conversation."), frappe.PermissionError)


def reply_addresses(last, own: str, reply_all: bool) -> tuple[list[str], list[str]]:
	"""To: who wrote the last mail (or, if we wrote it, its recipients). Reply all also copies the rest."""
	own = own.lower()
	if last.sent_or_received == "Received":
		to = split_emails(last.sender or "")
		rest = split_emails(last.recipients or "") + split_emails(last.cc or "")
	else:
		to = split_emails(last.recipients or "")
		rest = split_emails(last.cc or "")
	to = _unique([a for a in to if _address(a) != own])
	if not reply_all:
		return to, []
	taken = {_address(a) for a in to}
	cc = _unique([a for a in rest if _address(a) != own and _address(a) not in taken])
	return to, cc


def _address(value: str) -> str:
	return frappe.utils.parse_addr(value)[1].lower()


def _unique(addresses: list[str]) -> list[str]:
	seen, out = set(), []
	for a in addresses:
		if _address(a) not in seen:
			seen.add(_address(a))
			out.append(a)
	return out


def _html(text: str) -> str:
	"""The typed reply as HTML: escaped, line breaks kept."""
	return "<div>" + escape(text or "").replace("\n", "<br>") + "</div>"


def _own_files(files: list[str] | None) -> list[str]:
	"""Only private files the user uploaded and nothing else holds yet."""
	if not files:
		return []
	rows = frappe.get_all(
		"File",
		filters={"name": ["in", files], "owner": frappe.session.user, "is_private": 1},
		fields=["name", "attached_to_name"],
	)
	if len(rows) != len(set(files)) or any(r.attached_to_name for r in rows):
		frappe.throw(_("Attach only files you uploaded for this reply."), frappe.PermissionError)
	return [r.name for r in rows]
