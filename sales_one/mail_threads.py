"""The thread of each email (Communication.sales_one_thread), see sales_one/mail.py."""

import frappe
from frappe.utils import add_months, get_datetime, getdate

from sales_one.mail import COMM, REALTIME_EVENT, THREAD, access_map


def on_communication_insert(doc, method=None):
	"""Give a new email its thread, and tell the mailbox's users. One lookup and one update."""
	if doc.communication_medium != "Email" or doc.communication_type != "Communication":
		return
	# before migrate adds the field, do nothing: incoming mail must never fail here
	if not frappe.get_meta(COMM).has_field(THREAD):
		return
	thread_of = doc.name
	if doc.in_reply_to:
		thread_of = frappe.db.get_value(COMM, doc.in_reply_to, THREAD) or doc.in_reply_to
	doc.db_set(THREAD, thread_of, update_modified=False)
	if doc.email_account:
		tell(doc.email_account, thread_of)


def tell(account: str, thread_name: str):
	for user in access_map().get(account, []):
		frappe.publish_realtime(
			REALTIME_EVENT, {"thread": thread_name, "account": account}, user=user, after_commit=True
		)


def ensure_thread_field():
	"""The thread field on Communication and its indexes. Safe to run on every migrate."""
	from frappe.custom.doctype.custom_field.custom_field import create_custom_field

	if not frappe.db.has_column(COMM, THREAD):
		create_custom_field(
			COMM,
			{
				"fieldname": THREAD,
				"label": "Sales One Thread",
				"fieldtype": "Data",
				"insert_after": "in_reply_to",
				"read_only": 1,
				"hidden": 1,
				"no_copy": 1,
			},
		)
	frappe.db.add_index(COMM, ["email_account", THREAD, "communication_date"], "sales_one_mail_list")
	frappe.db.add_index(COMM, [THREAD, "communication_date"], "sales_one_mail_thread")


def fill_threads():
	"""Background job: give older email its thread, a month at a time, oldest first, so a reply
	finds its parent's thread already set."""
	c = frappe.qb.DocType(COMM)
	email = (
		(c.communication_medium == "Email")
		& (c.communication_type == "Communication")
		& c.email_account.isnotnull()
		& (c.email_account != "")
	)
	first = (
		frappe.qb.from_(c)
		.select(c.creation)
		.where(email & c[THREAD].isnull())
		.orderby(c.creation)
		.limit(1)
		.run()
	)
	if not first:
		return
	month = getdate(first[0][0]).replace(day=1)
	end = get_datetime(frappe.utils.now_datetime())
	while get_datetime(month) <= end:
		after = add_months(month, 1)
		_fill_window(c, email & (c.creation >= month) & (c.creation < after))
		# a long background job: keep each month's work, so a failure later loses only that month
		frappe.db.commit()  # nosemgrep
		month = after


def _fill_window(c, window):
	"""Thread starters get their own name; then replies take their parent's thread, one level of
	the reply chain at a time; a reply whose parent is gone starts its own thread."""
	frappe.qb.update(c).set(c[THREAD], c.name).where(
		window & c[THREAD].isnull() & (c.in_reply_to.isnull() | (c.in_reply_to == ""))
	).run()
	parent = frappe.qb.DocType(COMM).as_("parent")
	for _level in range(30):
		pending = (
			frappe.qb.from_(c)
			.join(parent)
			.on(parent.name == c.in_reply_to)
			.select(c.name, parent[THREAD])
			.where(window & c[THREAD].isnull() & parent[THREAD].isnotnull())
			.limit(5000)
		).run()
		if not pending:
			break
		for name, thread_of in pending:
			frappe.db.set_value(COMM, name, THREAD, thread_of, update_modified=False)
	frappe.qb.update(c).set(c[THREAD], c.name).where(window & c[THREAD].isnull()).run()
