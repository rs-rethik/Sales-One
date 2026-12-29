"""AI reply suggestions for the Chat tab: up to three short replies to what the customer last wrote,
for a WhatsApp chat or an email thread. The user taps one into the reply box and edits it there;
nothing is sent from here.

The AI call is Sales One's own (sales_one/ai.py, the key in Sales One Settings). The facts are read
from Pranera Connect when it is installed: the knowledge base, item prices and stock, the
customer's open orders and, for a chat, the CRM record. A suggestion may only use numbers that are
in those facts or in the customer's own words; one that brings any other number is dropped.
"""

import re

import frappe
from frappe import _
from frappe.query_builder import Order
from frappe.utils import strip_html

from sales_one import ai, chat, mail
from sales_one.plain_text import without_unseen

MAX_REPLIES = 3
# each tap is a paid AI call: a user gets this many a minute
PER_MINUTE = 10
HISTORY = 12
MAIL_CHARS = 1500
# an email's quoted earlier mails start here; only the new text is read
QUOTE_START = re.compile(r"<blockquote|<div[^>]*class=\"[^\"]*(gmail_quote|moz-cite-prefix)", re.IGNORECASE)

SYSTEM_PROMPT = """You help a company's sales rep answer a customer. You get the conversation, the customer's latest messages and DATA sources. Write up to three different replies the rep could send next.
- Use facts only from DATA. Never invent prices, stock, dates, discounts or promises. Quote every number exactly as DATA gives it; do not calculate new figures.
- When DATA doesn't cover what the customer asks, a reply may say the rep will check and come back, or ask the customer a useful question. Never guess.
- CRM CONTEXT is internal background. Use it to understand the situation, never quote or reveal it.
- Make the replies differ: for example a direct answer, a shorter one, and one that asks a question or moves the sale on.
- Reply in the customer's language and tone. Plain text, no markdown, no signature.
{channel_rule}{business}"""

CHANNEL_RULES = {
	"whatsapp": "- WhatsApp: one to three short sentences each, as people write in chat.",
	"email": "- Email: a short email body each: a greeting line with the customer's name when known, then two to five sentences. No subject line and no closing line such as 'Regards,' or a name: the mailbox adds the signature.",
}

SCHEMA = {
	"type": "object",
	"properties": {"replies": {"type": "array", "items": {"type": "string"}}},
	"required": ["replies"],
	"additionalProperties": False,
}


def for_chat(name: str) -> list[str]:
	"""Suggestions for a WhatsApp chat. Pranera Connect checks that the user may open it."""
	from periskope_connector import answer, crm_context
	from periskope_connector.api import inbox
	from periskope_connector.text_rules import readable_text

	row = inbox.get_chat(name)
	messages = _chat_messages(name)
	customer = _latest_from_customer(messages, lambda m: m.direction == "Incoming", readable_text)
	if not customer:
		frappe.throw(_("There's no customer message to answer in this chat yet."))
	history = "\n".join(
		f"{'Customer' if m.direction == 'Incoming' else 'Rep'}: {readable_text(m)}"
		for m in messages
		if readable_text(m)
	)
	context = crm_context.build(row.get("chat_id")) if row.get("chat_id") else None
	sources = answer.gather(customer, row.get("contact_number") or "", bool(row.get("is_group")))
	sources += crm_context.customer_sources(context)
	background = crm_context.reply_text(context) if context else ""
	return _suggest("whatsapp", history, customer, sources, background)


def for_mail(name: str) -> list[str]:
	"""Suggestions for an email thread in one of the user's mailboxes."""
	mails = mail.thread_mails(name)[-HISTORY:]
	customer = _latest_from_customer(mails, lambda m: m.sent_or_received == "Received", _mail_text)
	if not customer:
		frappe.throw(_("There's no customer email to answer in this thread yet."))
	history = "\n\n".join(
		f"{'Customer' if m.sent_or_received == 'Received' else 'Rep'} "
		f"({m.sender_full_name or m.sender}): {_mail_text(m)}"
		for m in mails
	)
	history = f"Subject: {mail.clean_subject(mails[0].subject)}\n\n{history}"
	sources = []
	if chat.installed():
		from periskope_connector import answer

		# no phone number on an email, so no orders: the knowledge base and items only
		sources = answer.gather(customer, "", is_group=True)
	return _suggest("email", history, customer, sources, "")


def _suggest(channel: str, history: str, customer: str, sources: list[dict], background: str) -> list[str]:
	data = "\n".join(f"[{s['id']}] {s['title']}: {s['text']}" for s in sources) or "(none)"
	parts = [f"CRM CONTEXT (internal, never quote):\n{background}"] if background else []
	parts += [f"DATA:\n{data}", f"CONVERSATION:\n{history}", f"CUSTOMER'S LATEST:\n{customer}"]
	business = ai.business_context()
	system = SYSTEM_PROMPT.format(
		channel_rule=CHANNEL_RULES[channel],
		business=f"\n\nABOUT THE COMPANY:\n{business}" if business else "",
	)
	try:
		reply = ai.complete_json(system, "\n\n".join(parts), SCHEMA, 1200)
	except frappe.ValidationError:
		raise
	except Exception:
		# an outside service: its errors are many and not the user's to read
		frappe.log_error(title="Sales One: AI reply suggestions failed")
		frappe.throw(_("The AI didn't answer. Please try again in a moment."))

	replies = []
	for text in reply.get("replies") or []:
		text = (text or "").strip() if isinstance(text, str) else ""
		if text and text not in replies and _grounded(text, sources, customer):
			replies.append(text)
	if not replies:
		frappe.throw(_("The AI had no safe reply to suggest here. Please write this one yourself."))
	return replies[:MAX_REPLIES]


def _grounded(reply: str, sources: list[dict], customer: str) -> bool:
	"""Every number in the reply is in a source or in what the customer wrote."""
	allowed = ai.numbers_in(customer)
	for source in sources:
		allowed |= ai.numbers_in(source["text"]) | ai.numbers_in(source["title"])
	return ai.numbers_in(reply) <= allowed


def _chat_messages(name: str) -> list:
	"""The chat's last messages, oldest first."""
	m = frappe.qb.DocType("Periskope Message")
	rows = (
		frappe.qb.from_(m)
		.select(m.direction, m.message_type, m.body, m.transcript)
		.where((m.periskope_chat == name) & (m.is_deleted == 0))
		.orderby(m.message_timestamp, order=Order.desc)
		.limit(HISTORY)
	).run(as_dict=True)
	rows.reverse()
	return rows


def _latest_from_customer(rows: list, from_customer, text_of) -> str:
	"""What the customer wrote after the rep's last message: the part a reply answers."""
	latest = []
	for row in reversed(rows):
		if not from_customer(row):
			break
		text = text_of(row)
		if text:
			latest.append(text)
	return "\n".join(reversed(latest))


def _mail_text(row) -> str:
	"""An email's own new text, without the earlier mails it quotes."""
	html = row.get("content") or ""
	quote = QUOTE_START.search(html)
	if quote:
		html = html[: quote.start()]
	text = strip_html(mail.BLOCK_END.sub("\n\\g<0>", without_unseen(html)))
	text = re.sub(r"\n\s*\n+", "\n", text).strip()
	return text[:MAIL_CHARS]
