"""Ask AI on the Stock page, answered by Jarvis (sales_one/jarvis_chat.py).

A Jarvis skill, SKILL, gives Jarvis the stock rules of Sales One and asks it to end the reply with a
block that names the fabric, colour, dia and quantity. Sales One draws the stock card for that block
from ERPNext (sales_one/stock_ask.py), so the number on the card is the one the Stock page shows.
"""

import frappe
from frappe import _

from sales_one import jarvis_chat, stock, stock_ask

PER_MINUTE = 10
MAX_QUESTION = 300
SKILL = "sales-stock-check"
# the block Jarvis ends a stock answer with
BLOCK = "stock-request"
SKILL_DESCRIPTION = "Answers a Sales One stock question about a fabric, a colour, a dia and a quantity."
SKILL_INSTRUCTIONS = """A sales person asks from the Sales One mobile app, often on a call with a customer. Answer fast.

How stock is kept here:
- Each Item is one fabric in one colour and one dia. Item.commercial_name is the fabric's trade name ("MARS 200"). Item.color is the colour ("TRUE NAVY"). Item.width is the dia ("68OW").
- People say short names: "mars navy" means commercial_name like MARS and color like NAVY. Match words in any order, ignoring case.
- Collars and cuffs are their own fabrics ("MARS COLLAR Y") and are kept in pieces. A fabric is kept by weight.
- Use only items that are not disabled, are stock items and are not templates.{prefix_rule}
- Available to sell = Bin.actual_qty minus Bin.reserved_qty, summed over all warehouses, never below 0. Give this number, in the item's stock unit, not the total stock.

How to answer:
- Read only. Never create or change a record for this skill.
- Reply in one or two short plain sentences. No tables, no headings, no bold, no lists.
- When a quantity was asked, say whether the available stock covers it, or how much is short.
- A follow-up such as "what about rama blue?" keeps the fabric, dia and quantity of the question before it.
- The app shows a stock card with the dias under your reply, so do not list every dia.

When the question is about the stock of a fabric or a colour, end the reply with this block, exactly in this form, with what the person asked for (the fabric and colour as the Item fields hold them):

```{block}
{{"fabric": "MARS 200", "colour": "TRUE NAVY", "dia": "", "quantity": 500, "unit": "kg"}}
```

Use "" for a part that was not asked, 0 for no quantity, and "kg" or "pcs" for the unit. Leave the block out when the question is not about a fabric's stock."""


def is_ready(user: str | None = None) -> bool:
	"""Whether Ask AI can be shown."""
	return jarvis_chat.is_ready(SKILL, user)


def ask(question: str, conversation: str | None = None) -> dict:
	"""Send the question to Jarvis. The reply comes on the socket; `answer` reads the finished one."""
	question = stock.visible(question).strip()[:MAX_QUESTION]
	if not question:
		frappe.throw(_("Ask about a fabric or a colour."))
	_require_jarvis()
	return jarvis_chat.send(SKILL, question, conversation)


def answer(conversation: str, message: str) -> dict:
	"""Jarvis's reply to the question saved as `message`, and the stock card for what it names."""
	_require_jarvis()
	shown, content = jarvis_chat.reply(conversation, message)
	return {**shown, "card": _card(content)} if shown["done"] else shown


def install_skill() -> str:
	"""Create Jarvis's stock skill for Sales One users, or bring its instructions up to date.
	Run it once on a site with Jarvis, and again when the item code prefix in Sales One Settings
	changes: bench --site <site> execute sales_one.stock_jarvis.install_skill"""
	return jarvis_chat.install_skill(SKILL, SKILL_DESCRIPTION, _instructions())


def _instructions() -> str:
	prefix = frappe.db.get_single_value("Sales One Settings", "item_code_prefix")
	rule = f' Use only items whose code starts with "{prefix}".' if prefix else ""
	return SKILL_INSTRUCTIONS.format(prefix_rule=rule, block=BLOCK)


def _require_jarvis() -> None:
	if not is_ready():
		frappe.throw(_("Ask AI needs Jarvis and its stock skill on this site."), frappe.PermissionError)


def _card(content: str | None) -> dict | None:
	"""The stock card for the block Jarvis ended its reply with, if it wrote one that reads."""
	request = jarvis_chat.block(BLOCK, content)
	if not request:
		return None
	request = stock_ask.clean(request)
	if not (request["fabric"] or request["colour"]):
		return None
	card = stock_ask.card(request)
	return card if card["found"] else None
