"""Email in Sales One's Chat.

A manager shares an Email Account with users in Sales One Settings (the Mailboxes table, in Desk). The account keeps its own login:
Frappe fetches its mail into Communication and sends replies through it. Sales One never reads the
password.

Frappe links a reply to the mail it answers (`in_reply_to`) but keeps no thread id, and following that
chain for every row of a list would be slow. So each email Communication gets `sales_one_thread`: the
name of the first mail of its thread, set when it is made and filled for older mail by a job.

Access is Sales One's own: a user reads a mailbox listed for them. Communication's permissions are
not used (a sales user has none), so every read here checks the mailbox first and then reads with
the query builder.
"""

import re

import frappe
from frappe import _
from frappe.query_builder import Case, Order
from frappe.query_builder.functions import Count, Max, Sum
from frappe.utils import strip_html
from frappe.utils.caching import redis_cache

COMM = "Communication"
THREAD = "sales_one_thread"
PAGE = 50
THREAD_MESSAGES = 100
PREVIEW = 140
REPLY_PREFIX = re.compile(r"^\s*((re|fw|fwd)\s*:\s*)+", re.IGNORECASE)
REALTIME_EVENT = "sales_one_mail"
BLOCK_END = re.compile(r"<(br|/p|/div|/li|/tr|/h\d)[^>]*>", re.IGNORECASE)

# --- Access -------------------------------------------------------------------------------------


@redis_cache(ttl=3600)
def _access() -> dict[str, list[str]]:
	"""{Email Account: [users]}, from the Mailboxes table in Sales One Settings."""
	out = {}
	for row in frappe.get_all(
		"Sales One Mailbox Access",
		filters={"parenttype": "Sales One Settings", "parent": "Sales One Settings"},
		fields=["email_account", "user"],
	):
		out.setdefault(row.email_account, []).append(row.user)
	return out


def clear_access():
	_access.clear_cache()


def access_map() -> dict[str, list[str]]:
	return _access()


def accounts_of(user: str | None = None) -> list[str]:
	"""The Email Accounts whose mail the user may read in Sales One."""
	user = user or frappe.session.user
	return sorted(account for account, users in _access().items() if user in users)


def has_mail(user: str | None = None) -> bool:
	return bool(accounts_of(user))


def _accounts(account: str | None) -> list[str]:
	"""The user's mailboxes, or the one asked for if it is theirs."""
	mine = accounts_of()
	if not account:
		return mine
	if account not in mine:
		frappe.throw(_("You can't open the mailbox {0}.").format(account), frappe.PermissionError)
	return [account]


def mailboxes() -> list[dict]:
	"""The user's mailboxes for the picker: name, address, and whether replies can go out."""
	names = accounts_of()
	if not names:
		return []
	rows = frappe.get_all(
		"Email Account",
		filters={"name": ["in", names]},
		fields=["name", "email_id", "enable_outgoing"],
		order_by="name asc",
	)
	return [{"name": r.name, "email": r.email_id, "can_reply": bool(r.enable_outgoing)} for r in rows]


# --- Lists --------------------------------------------------------------------------------------


def threads(
	account: str | None = None,
	unread: bool = False,
	search: str | None = None,
	start: int = 0,
	limit: int = PAGE,
):
	"""A page of threads, newest first: who, the subject, the last mail's first line, unread count."""
	accounts = _accounts(account)
	if not accounts:
		return {"threads": [], "total": 0, "start": start}
	c = frappe.qb.DocType(COMM)
	unread_count = Sum(Case().when((c.sent_or_received == "Received") & (c.seen == 0), 1).else_(0))
	grouped = (
		frappe.qb.from_(c)
		.select(
			c[THREAD].as_("thread"),
			Max(c.communication_date).as_("last_at"),
			Count("*").as_("count"),
			unread_count.as_("unread"),
			Max(c.has_attachment).as_("has_attachment"),
		)
		.where(_mail_of(c, accounts))
		.groupby(c[THREAD])
	)
	if search and search.strip():
		# a thread matches when any of its mails does; the row still counts all of its mails
		like = f"%{search.strip()}%"
		m = frappe.qb.DocType(COMM).as_("m")
		matching = (
			frappe.qb.from_(m)
			.select(m[THREAD])
			.where(_mail_of(m, accounts))
			.where(m.subject.like(like) | m.sender.like(like) | m.sender_full_name.like(like))
		)
		grouped = grouped.where(c[THREAD].isin(matching))
	if unread:
		grouped = grouped.having(unread_count > 0)
	total = frappe.qb.from_(grouped).select(Count("*")).run()[0][0]
	page = (
		grouped.orderby(Max(c.communication_date), order=Order.desc)
		.limit(limit)
		.offset(start)
		.run(as_dict=True)
	)
	_add_latest(page)
	return {"threads": page, "total": total, "start": start}


def counts() -> dict[str, int]:
	"""The user's threads, all and unread, for the Email and All chips. One query."""
	accounts = accounts_of()
	if not accounts:
		return {"all": 0, "unread": 0}
	c = frappe.qb.DocType(COMM)
	unread = Case().when((c.sent_or_received == "Received") & (c.seen == 0), c[THREAD])
	row = (
		frappe.qb.from_(c)
		.select(Count(c[THREAD]).distinct().as_("all"), Count(unread).distinct().as_("unread"))
		.where(_mail_of(c, accounts))
	).run(as_dict=True)[0]
	return {"all": row["all"] or 0, "unread": row["unread"] or 0}


def _mail_of(c, accounts: list[str]):
	return (
		c.email_account.isin(accounts)
		& (c.communication_medium == "Email")
		& (c.communication_type == "Communication")
		& c[THREAD].isnotnull()
	)


def _add_latest(page: list[dict]):
	"""Fill each thread row with its last mail and the people in it, in one query."""
	if not page:
		return
	c = frappe.qb.DocType(COMM)
	rows = (
		frappe.qb.from_(c)
		.select(
			c[THREAD].as_("thread"),
			c.name,
			c.subject,
			c.sender,
			c.sender_full_name,
			c.recipients,
			c.sent_or_received,
			c.text_content,
			c.content,
			c.email_account,
		)
		.where(c[THREAD].isin([t.thread for t in page]))
		.orderby(c.communication_date, order=Order.desc)
		.limit(PAGE * 20)
	).run(as_dict=True)
	by_thread = {}
	for row in rows:
		by_thread.setdefault(row.thread, []).append(row)
	for item in page:
		mails = by_thread.get(item.thread) or []
		last = mails[0] if mails else frappe._dict()
		item.name = last.name
		item.subject = clean_subject(last.subject)
		item.preview = preview(last)
		item.email_account = last.email_account
		item.people = _people(mails)


def _people(mails: list[dict]) -> list[str]:
	"""The senders of a thread, oldest first, each once; our own mail is "me"."""
	out = []
	for mail in reversed(mails):
		who = "me" if mail.sent_or_received == "Sent" else (mail.sender_full_name or mail.sender or "")
		if who and who not in out:
			out.append(who)
	return out


def clean_subject(subject: str | None) -> str:
	return REPLY_PREFIX.sub("", subject or "").strip() or _("(no subject)")


def preview(mail) -> str:
	# a space where a paragraph or line ends, so "Dear Sir,</p><p>Please" reads as two words
	text = mail.get("text_content") or strip_html(BLOCK_END.sub(r" \g<0>", mail.get("content") or ""))
	return " ".join(text.split())[:PREVIEW]


# --- One thread ---------------------------------------------------------------------------------


def thread(name: str) -> dict:
	"""A thread's mails, oldest first, with attachments; refused unless it is in the user's mailbox."""
	mails = thread_mails(name)
	names = [m.name for m in mails]
	files = frappe.get_all(
		"File",
		filters={"attached_to_doctype": COMM, "attached_to_name": ["in", names]},
		fields=["name", "file_name", "file_url", "file_size", "attached_to_name"],
		order_by="creation asc",
	)
	by_mail = {}
	for f in files:
		by_mail.setdefault(f.attached_to_name, []).append(f)
	for mail in mails:
		attached = by_mail.get(mail.name, [])
		mail.content = _with_file_links(mail.content or "", attached)
		mail.attachments = [
			{"name": f.name, "file_name": f.file_name, "file_size": f.file_size, "url": file_url(f.name)}
			for f in attached
		]
		mail.record = _record(mail)
	return {
		"thread": name,
		"subject": clean_subject(mails[-1].subject),
		"email_account": mails[-1].email_account,
		"mails": mails,
		"can_reply": bool(frappe.db.get_value("Email Account", mails[-1].email_account, "enable_outgoing")),
	}


def thread_mails(name: str) -> list[dict]:
	accounts = accounts_of()
	c = frappe.qb.DocType(COMM)
	mails = (
		frappe.qb.from_(c)
		.select(
			c.name,
			c.subject,
			c.sender,
			c.sender_full_name,
			c.recipients,
			c.cc,
			c.communication_date,
			c.sent_or_received,
			c.content,
			c.seen,
			c.email_account,
			c.reference_doctype,
			c.reference_name,
			c.has_attachment,
		)
		.where((c[THREAD] == name) & c.email_account.isin(accounts or [""]))
		.orderby(c.communication_date, order=Order.desc)
		.limit(THREAD_MESSAGES)
	).run(as_dict=True)
	if not mails:
		frappe.throw(_("This email isn't in a mailbox you can open."), frappe.PermissionError)
	mails.reverse()
	return mails


def _record(mail) -> dict | None:
	"""The lead or deal a mail is filed under, when the user may open it in Sales One."""
	doctype, name = mail.reference_doctype, mail.reference_name
	if doctype not in ("CRM Lead", "CRM Deal") or not name:
		return None
	if not frappe.has_permission(doctype, "read", name):
		return None
	field = "organization" if doctype == "CRM Deal" else "lead_name"
	return {"doctype": doctype, "name": name, "title": frappe.db.get_value(doctype, name, field) or name}


def file_url(file: str) -> str:
	return f"/api/method/sales_one.api.mail.attachment?file={file}"


def _with_file_links(content: str, files: list[dict]) -> str:
	"""Point a mail's inline pictures at Sales One's attachment link: a private file's own link
	needs Communication permission, which a sales user lacks."""
	for f in files:
		if f.file_url:
			content = content.replace(f.file_url, file_url(f.name))
	return content


def attachment(file: str):
	"""A mail's attachment, if the mail is in one of the user's mailboxes."""
	row = frappe.db.get_value("File", file, ["attached_to_doctype", "attached_to_name"], as_dict=True)
	if not row or row.attached_to_doctype != COMM:
		frappe.throw(_("File not found."), frappe.DoesNotExistError)
	account = frappe.db.get_value(COMM, row.attached_to_name, "email_account")
	if not account or account not in accounts_of():
		frappe.throw(_("This file isn't in a mailbox you can open."), frappe.PermissionError)
	doc = frappe.get_doc("File", file)
	frappe.local.response.filename = doc.file_name
	frappe.local.response.filecontent = doc.get_content()
	frappe.local.response.type = "download"
	frappe.local.response.display_content_as = "inline"


def mark_seen(name: str):
	"""Mark a thread's received mail read, with Frappe's own `seen` flag."""
	accounts = accounts_of()
	c = frappe.qb.DocType(COMM)
	(
		frappe.qb.update(c)
		.set(c.seen, 1)
		.where(
			(c[THREAD] == name)
			& c.email_account.isin(accounts or [""])
			& (c.sent_or_received == "Received")
			& (c.seen == 0)
		)
	).run()
