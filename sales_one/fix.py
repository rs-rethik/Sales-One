"""The Fix button in Chat's reply boxes: the user's own text with its spelling, grammar and
punctuation corrected, through Sales One's AI (sales_one/ai.py).

It keeps the user's words, language and meaning. A fix that changes any number (a price, a quantity,
a date) is refused, so the AI can't slip a different figure into a message the user is about to send.
"""

import frappe
from frappe import _

from sales_one import ai

MAX_CHARS = 4096
CHANNELS = ("whatsapp", "email")

SYSTEM_PROMPT = """You correct a sales rep's message to a customer before it is sent ({channel}).
- Fix spelling, grammar, punctuation and capitalisation only. Expand chat shorthand such as "pls" or "tmrw" into words.
- Keep the rep's meaning, language, tone, line breaks, names and every number exactly as written. Do not add or remove facts, greetings or signatures.
- If the text is already correct, return it unchanged.
- Return only the corrected text in "text"."""

SCHEMA = {
	"type": "object",
	"properties": {"text": {"type": "string"}},
	"required": ["text"],
	"additionalProperties": False,
}


def fix_text(text: str, channel: str) -> str:
	text = (text or "").strip()
	if not text:
		frappe.throw(_("Type a message first, then tap Fix."))
	if len(text) > MAX_CHARS:
		frappe.throw(_("Fix works on messages up to {0} characters.").format(MAX_CHARS))
	if channel not in CHANNELS:
		frappe.throw(_("Fix works in WhatsApp chats and email, not in {0}.").format(channel))
	try:
		reply = ai.complete_json(SYSTEM_PROMPT.format(channel=channel), text, SCHEMA, 2000)
	except frappe.ValidationError:
		raise
	except Exception:
		# an outside service: its errors are many and not the user's to read
		frappe.log_error(title="Sales One: AI text fix failed")
		frappe.throw(_("The AI didn't answer. Please try again in a moment."))
	fixed = (reply.get("text") or "").strip()
	if not fixed:
		frappe.throw(_("The AI returned no text. Your message is unchanged."))
	if ai.numbers_in(fixed) != ai.numbers_in(text):
		frappe.throw(_("The fix changed a number, so it wasn't used. Your message is unchanged."))
	return fixed
