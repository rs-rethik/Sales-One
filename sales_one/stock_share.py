"""Sharing stock with a customer from the Stock page: the lines a Sales Person ticked, with today's
numbers, and a log of every list sent (who, to which customer, how, which lines).

The numbers are sales_one/stock_board.py's. The page writes the message itself and caps the quantities
a customer sees; the log keeps the exact ones.
"""

import frappe
from frappe import _
from frappe.utils import now_datetime

from sales_one import stock_board

SHARE = "Sales One Stock Share"
MAX_LINES = 40
CHANNELS = ("WhatsApp", "Email", "Other")
FORMATS = ("Text", "Image")
SHARES_A_MINUTE = 20


def rows(pairs: list) -> list[dict]:
	"""The ticked (fabric, colour) lines with today's numbers, in the order they were ticked. A line
	whose items are gone, or that the user may not read, is left out."""
	wanted = [(str(fabric), str(colour)) for fabric, colour in pairs[:MAX_LINES]]
	found = stock_board.rows_of(wanted)
	return [found[pair] for pair in wanted if pair in found]


def log(user: str, pairs: list, channel: str, share_format: str, customer: str | None = None) -> str:
	"""Note one shared list. Returns the name of the log entry."""
	if channel not in CHANNELS:
		frappe.throw(_("The channel must be one of {0}.").format(", ".join(CHANNELS)))
	if share_format not in FORMATS:
		frappe.throw(_("The format must be one of {0}.").format(", ".join(FORMATS)))
	if customer:
		frappe.has_permission("Customer", "read", doc=customer, throw=True)
	lines = rows(pairs)
	if not lines:
		frappe.throw(_("Tick the stock lines to share first."))
	doc = frappe.get_doc(
		{
			"doctype": SHARE,
			"user": user,
			"shared_on": now_datetime(),
			"customer": customer or None,
			"channel": channel,
			"share_format": share_format,
			"lines": [
				{
					"fabric": line["fabric"],
					"colour": line["colour"],
					"uom": line["uom"],
					"available": line["available"],
				}
				for line in lines
			],
		}
	)
	# the app's own log of what the user sent: users have no role on it
	doc.insert(ignore_permissions=True)
	return doc.name
