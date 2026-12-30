"""Sales One's questions to Jarvis (the AI inside ERPNext): Ask AI on Stock (sales_one/stock_jarvis.py) and
the reports it builds (sales_one/report_jarvis.py).

A question goes to Jarvis's own chat (jarvis.chat.api.send_message) and the reply streams to the page on
Jarvis's socket event, "jarvis:event". A Jarvis skill tells it how to answer, and to end the reply with a
block that Sales One reads. Jarvis has no API for other apps. These are the calls its own chat makes.
"""

import re

import frappe
from frappe import _

SKILL_DOCTYPE = "Jarvis Custom Skill"
SKILL_ROLE = "Sales One User"
FENCE = "```"
# the blocks Sales One's skills end a reply with, and Jarvis's own blocks for its chat page
ANY_BLOCK = re.compile(r"```(?:stock-request|report-recipe|jarvis-[a-z]+).*?(?:```|$)", re.DOTALL)
# machine codes Jarvis refuses a message with; any other reason is already a sentence
REFUSALS = {
	"usage_limit": _("You have reached your Jarvis usage limit."),
	"subscription_suspended": _("The Jarvis subscription of this site is suspended."),
	"llm_not_configured": _("Jarvis has no AI model set up yet."),
	"maintenance": _("Jarvis is under maintenance. Try again in a while."),
	"site_is_copy": _("Jarvis is switched off on this copy of the site."),
}


def is_ready(skill: str, user: str | None = None) -> bool:
	"""Whether Jarvis is installed, the user may use it and this skill exists."""
	if "jarvis" not in frappe.get_installed_apps():
		return False
	from jarvis.permissions import has_jarvis_access

	return has_jarvis_access(user) and bool(
		frappe.db.exists(SKILL_DOCTYPE, {"skill_name": skill, "enabled": 1})
	)


def send(skill: str, words: str, conversation: str | None = None) -> dict:
	"""Send a question to Jarvis. The reply comes on the socket; ``reply`` reads the finished one."""
	from jarvis.chat.api import send_message

	sent = send_message(conversation=conversation or None, message=f"/{skill} {words}")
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


def reply(conversation: str, message: str) -> tuple[dict, str]:
	"""Jarvis's reply to the question saved as ``message``, to show, and its whole text with the blocks.
	``done`` is false while Jarvis is still writing. Jarvis checks that the chat is the user's own."""
	from jarvis.chat.api import get_conversation

	rows = get_conversation(conversation)["messages"]
	asked = next((index for index, row in enumerate(rows) if row["name"] == message), None)
	if asked is None:
		frappe.throw(_("This question is not in the conversation."), frappe.DoesNotExistError)
	replies = [row for row in rows[asked + 1 :] if row["role"] == "assistant"]
	if not replies or replies[-1].get("streaming") or replies[-1].get("recovering"):
		return {"done": False, "text": readable(replies[-1]["content"]) if replies else ""}, ""
	last = replies[-1]
	# a change Jarvis proposes waits for a yes in Jarvis itself; Sales One only reads
	waiting = any(row.get("tool_status") == "pending" for row in rows[asked + 1 :])
	shown = {
		"done": True,
		"text": readable(last["content"]),
		"error": last.get("error") or "",
		"needs_approval": waiting,
	}
	return shown, last["content"] or ""


def readable(content: str | None) -> str:
	"""The reply without the blocks meant for a program, also while one is half written."""
	text = ANY_BLOCK.sub("", content or "")
	# a fence with no end yet is a block whose name is still being written
	if text.count(FENCE) % 2:
		text = text[: text.rindex(FENCE)]
	return text.strip()


def block(name: str, content: str | None) -> dict | None:
	"""What the reply's ``name`` block holds, if it wrote one that reads."""
	found = re.search(FENCE + name + r"\s*(\{.*?\})\s*" + FENCE, content or "", re.DOTALL)
	if not found:
		return None
	try:
		held = frappe.parse_json(found.group(1))
	except ValueError:
		return None
	return held if isinstance(held, dict) else None


def install_skill(skill: str, description: str, instructions: str) -> str:
	"""Create one of Sales One's Jarvis skills, or bring its instructions up to date."""
	frappe.only_for("System Manager")
	if "jarvis" not in frappe.get_installed_apps():
		frappe.throw(_("Jarvis is not installed on this site."))
	name = frappe.db.get_value(SKILL_DOCTYPE, {"skill_name": skill})
	doc = frappe.get_doc(SKILL_DOCTYPE, name) if name else frappe.new_doc(SKILL_DOCTYPE)
	doc.update(
		{
			"skill_name": skill,
			"description": description,
			"instructions": instructions,
			"enabled": 1,
			"user_invocable": 1,
			"use_in_file_box": 0,
			# a Role skill: every Sales One user may call it, and nobody else sees it
			"scope": "Role",
			"target_role": SKILL_ROLE,
		}
	)
	doc.save()
	return doc.name
