"""The emails of a deal or lead: the line each has in Activity, and one opened to read.

Both come from Communication, which keeps every email. Email Queue holds only what was sent, and Frappe
clears its old rows, so it is asked just for the status of an email Communication has none for yet."""

import re

import frappe
from frappe import _

from sales_one import record_files, scope

COMMUNICATION = "Communication"
FAILED = ("Error", "Bounced", "Soft-Bounced", "Rejected", "Expired", "Marked As Spam")
OPENED = ("Read", "Opened", "Clicked")
WAITING = ("Not Sent", "Sending", "Scheduled", "Delayed")
# the picture that tells us an email was opened; our own copy quoted in a reply must not
TRACKER = re.compile(r"<img\b[^>]*mark_email_as_seen[^>]*>", re.I)


def lines(names: list[str]) -> dict[str, dict]:
	"""What Activity shows of each email besides its subject: which way it went, who with, its status."""
	if not names:
		return {}
	mails = frappe.get_all(
		COMMUNICATION,
		filters={"name": ["in", names]},
		fields=["name", "sent_or_received", "sender", "sender_full_name", "recipients", "delivery_status"],
	)
	queued = _queued([m.name for m in mails if m.sent_or_received == "Sent" and not m.delivery_status])
	return {
		m.name: {
			"email": m.name,
			"sent": m.sent_or_received == "Sent",
			"with": m.recipients if m.sent_or_received == "Sent" else m.sender_full_name or m.sender,
			"status": _status(m, queued),
		}
		for m in mails
	}


def _queued(names: list[str]) -> dict[str, str]:
	if not names:
		return {}
	rows = frappe.get_all(
		"Email Queue",
		filters={"communication": ["in", names]},
		fields=["communication", "status"],
		order_by="creation asc",
	)
	return {row.communication: row.status for row in rows}


def _status(mail, queued: dict[str, str]) -> dict:
	"""The badge: ``text`` and ``tone``."""
	if mail.sent_or_received != "Sent":
		return {"text": _("Received"), "tone": "gray"}
	status = mail.delivery_status or queued.get(mail.name)
	if status in FAILED:
		return {"text": _("Failed"), "tone": "red"}
	if status in OPENED:
		return {"text": _("Opened"), "tone": "green"}
	if status in WAITING:
		return {"text": _("Waiting to send"), "tone": "amber"}
	if status in ("Sent", "Partially Sent", "Recipient Unsubscribed"):
		return {"text": _("Sent"), "tone": "blue"}
	return {"text": _("Status not known"), "tone": "gray"}


def get(doctype: str, name: str, email: str) -> dict:
	"""One email of the record, to read. A user who sees it in Activity may open it."""
	scope.check_access(doctype, name)
	if not record_files.may_read(doctype, name, COMMUNICATION, email):
		frappe.throw(_("This email isn't on a lead or deal you can open."), frappe.PermissionError)
	mail = frappe.db.get_value(
		COMMUNICATION,
		email,
		["name", "subject", "sender", "sender_full_name", "recipients", "cc", "content", "communication_date"],
		as_dict=True,
	)
	content = TRACKER.sub("", mail.content or "")
	files = []
	for file in frappe.get_all(
		"File",
		filters={"attached_to_doctype": COMMUNICATION, "attached_to_name": email},
		fields=["name", "file_name", "file_url"],
		order_by="creation asc",
	):
		url = record_files.url_of(doctype, name, file.name)
		if file.file_url and file.file_url in content:
			# a picture inside the text: its own link needs a right on Communication
			content = content.replace(file.file_url, url)
		else:
			files.append({"name": file.name, "file_name": file.file_name, "url": url})
	return {**mail, "content": content, "files": files, **lines([email])[email]}
