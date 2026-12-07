"""Sales One's AI in Chat: the Fix button. Reply suggestions are in api/chat.py and api/mail.py."""

import frappe
from frappe.rate_limiter import rate_limit

from sales_one import access, fix, suggest


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=suggest.PER_MINUTE, seconds=60)
def fix_text(text: str, channel: str) -> str:
	"""The text with its spelling and grammar corrected. Nothing is saved or sent."""
	access.require_user()
	return fix.fix_text(text, channel)
