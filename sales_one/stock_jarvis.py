"""Ask AI on the Stock page, answered by Jarvis (the AI inside ERPNext).

The question goes to Jarvis's own chat (jarvis.chat.api.send_message) and the reply streams to the
page on Jarvis's socket event, "jarvis:event". A Jarvis skill, SKILL, gives Jarvis the stock rules of
Sales One and asks it to end the reply with a block that names the fabric, colour, dia and quantity.
Sales One draws the stock card for that block from ERPNext (sales_one/stock_ask.py), so the number on
the card is the one the Stock page shows.

Jarvis has no API for other apps. These are the calls its own chat makes.
"""

import re

import frappe
from frappe import _

from sales_one import stock, stock_ask

PER_MINUTE = 10
MAX_QUESTION = 300
SKILL = "sales-stock-check"
SKILL_DOCTYPE = "Jarvis Custom Skill"
SKILL_ROLE = "Sales One User"
BLOCK = "stock-request"
FENCE = "```"
# the block Jarvis ends a stock answer with, and Jarvis's own blocks for its chat page
REQUEST_BLOCK = re.compile(r"```" + BLOCK + r"\s*(\{.*?\})\s*```", re.DOTALL)
ANY_BLOCK = re.compile(r"```(?:" + BLOCK + r"|jarvis-[a-z]+).*?(?:```|$)", re.DOTALL)
# machine codes Jarvis refuses a message with; any other reason is already a sentence
REFUSALS = {
	"usage_limit": _("You have reached your Jarvis usage limit."),
	"subscription_suspended": _("The Jarvis subscription of this site is suspended."),
	"llm_not_configured": _("Jarvis has no AI model set up yet."),
	"maintenance": _("Jarvis is under maintenance. Try again in a while."),
	"site_is_copy": _("Jarvis is switched off on this copy of the site."),
}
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
	"""Whether Ask AI can be shown: Jarvis is installed, the user may use it and its skill exists."""
	if "jarvis" not in frappe.get_installed_apps():
		return False
	from jarvis.permissions import has_jarvis_access

	return has_jarvis_access(user) and bool(
		frappe.db.exists(SKILL_DOCTYPE, {"skill_name": SKILL, "enabled": 1})
	)


def ask(question: str, conversation: str | None = None) -> dict:
	"""Send the question to Jarvis. The reply comes on the socket; `answer` reads the finished one."""
	question = stock.visible(question).strip()[:MAX_QUESTION]
	if not question:
		frappe.throw(_("Ask about a fabric or a colour."))
	_require_jarvis()
	from jarvis.chat.api import send_message

	sent = send_message(conversation=conversation or None, message=f"/{SKILL} {question}")
	# "confirmed": Jarvis took the words as a yes to a change waiting in that chat
	if not sent.get("ok") or sent.get("confirmed"):
		reason = sent.get("reason") or ""
		return {
			"ok": False,
			"message": REFUSALS.get(reason) or reason or _("Jarvis couldn't take the question."),
		}
	return {
		"ok": True,
		"conversation": sent["conversation_id"],
		"message": sent["message_id"],
		"run": sent["run_id"],
	}


def answer(conversation: str, message: str) -> dict:
	"""Jarvis's reply to the question saved as `message`, and the stock card for what it names.
	`done` is false while Jarvis is still writing. Jarvis checks that the chat is the user's own."""
	_require_jarvis()
	from jarvis.chat.api import get_conversation

	rows = get_conversation(conversation)["messages"]
	asked = next((index for index, row in enumerate(rows) if row["name"] == message), None)
	if asked is None:
		frappe.throw(_("This question is not in the conversation."), frappe.DoesNotExistError)
	replies = [row for row in rows[asked + 1 :] if row["role"] == "assistant"]
	if not replies or replies[-1].get("streaming") or replies[-1].get("recovering"):
		return {"done": False, "text": readable(replies[-1]["content"]) if replies else ""}
	reply = replies[-1]
	# a change Jarvis proposes waits for a yes in Jarvis itself; Ask AI only reads
	waiting = any(row.get("tool_status") == "pending" for row in rows[asked + 1 :])
	return {
		"done": True,
		"text": readable(reply["content"]),
		"error": reply.get("error") or "",
		"needs_approval": waiting,
		"card": _card(reply["content"]),
	}


def readable(content: str | None) -> str:
	"""The reply without the blocks meant for a program, also while one is half written."""
	text = ANY_BLOCK.sub("", content or "")
	# a fence with no end yet is a block whose name is still being written
	if text.count(FENCE) % 2:
		text = text[: text.rindex(FENCE)]
	return text.strip()


def install_skill() -> str:
	"""Create Jarvis's stock skill for Sales One users, or bring its instructions up to date.
	Run it once on a site with Jarvis, and again when the item code prefix in Sales One Settings
	changes: bench --site <site> execute sales_one.stock_jarvis.install_skill"""
	frappe.only_for("System Manager")
	if "jarvis" not in frappe.get_installed_apps():
		frappe.throw(_("Jarvis is not installed on this site."))
	name = frappe.db.get_value(SKILL_DOCTYPE, {"skill_name": SKILL})
	skill = frappe.get_doc(SKILL_DOCTYPE, name) if name else frappe.new_doc(SKILL_DOCTYPE)
	skill.update(
		{
			"skill_name": SKILL,
			"description": SKILL_DESCRIPTION,
			"instructions": _instructions(),
			"enabled": 1,
			"user_invocable": 1,
			"use_in_file_box": 0,
			# a Role skill: every Sales One user may call it, and nobody else sees it
			"scope": "Role",
			"target_role": SKILL_ROLE,
		}
	)
	skill.save()
	return skill.name


def _instructions() -> str:
	prefix = frappe.db.get_single_value("Sales One Settings", "item_code_prefix")
	rule = f' Use only items whose code starts with "{prefix}".' if prefix else ""
	return SKILL_INSTRUCTIONS.format(prefix_rule=rule, block=BLOCK)


def _require_jarvis() -> None:
	if not is_ready():
		frappe.throw(_("Ask AI needs Jarvis and its stock skill on this site."), frappe.PermissionError)


def _card(content: str | None) -> dict | None:
	"""The stock card for the block Jarvis ended its reply with, if it wrote one that reads."""
	found = REQUEST_BLOCK.search(content or "")
	if not found:
		return None
	try:
		request = frappe.parse_json(found.group(1))
	except ValueError:
		return None
	if not isinstance(request, dict):
		return None
	request = stock_ask.clean(request)
	if not (request["fabric"] or request["colour"]):
		return None
	card = stock_ask.card(request)
	return card if card["found"] else None
