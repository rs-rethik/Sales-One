"""A Sales Order's workflow on its page: where it stands, whose turn it is, what the user may do now, and
who approved or rejected it so far.

The rules are the site's own Workflow and Frappe runs every step (apply_workflow), so its conditions, the
order's validations and the site's scripts all count, as they do in Desk."""

import html
import re
from datetime import timedelta

import frappe
from frappe import _
from frappe.model.workflow import apply_workflow, has_approval_access, is_transition_condition_satisfied
from frappe.utils import cint, cstr, strip_html

from sales_one import selling
from sales_one.documents import SALES_ORDER
from sales_one.pipeline_filters import full_names

# Desk asks for the reason with this step (a form script), and saves it on the order first
CANCEL_REQUEST = "Request Cancellation"
REASON, REMARKS = "custom_cancellation_reason_type", "custom_cancellation_reason"
OTHER = "Other"
# a note typed with a step is saved right after it
TOGETHER = timedelta(seconds=10)
PAST = {
	"approve": "approved",
	"reject": "rejected",
	"submit": "submitted",
	"request": "requested",
	"send": "sent",
	"cancel": "cancelled",
}


def of(doc) -> dict:
	"""``doc``: a Sales Order the user may read."""
	workflow = selling._workflow(SALES_ORDER)
	history = _history(doc, workflow)
	if not workflow or not workflow.states:
		return {"state": None, "waiting": [], "actions": [], "history": history}
	state = state_of(doc, workflow)
	waits = is_waiting(workflow, state, doc.docstatus)
	steps = [row for row in history if row.get("state")]
	return {
		"state": state,
		"waiting": _roles(_moves(doc, workflow, state)) if waits else [],
		"since": steps[0]["time"] if steps else doc.creation,
		"actions": [_shown(doc, workflow, move) for move in _own_moves(doc, workflow, state)],
		"history": history,
	}


def state_of(doc, workflow) -> str:
	return doc.get(workflow.workflow_state_field) or workflow.states[0].state


def is_waiting(workflow, state: str, docstatus: int) -> bool:
	"""Whether someone still has to act. A draft always waits. A submitted order waits only in a state
	that is reached after submission ("Awaiting Cancellation Approval"): one reached by submitting is done,
	though its workflow lets someone ask to cancel it."""
	if cint(docstatus) != 1:
		return cint(docstatus) == 0
	drafts = {row.state for row in workflow.states if cint(row.doc_status) == 0}
	leads_on = any(move.state == state for move in workflow.transitions)
	submitting = any(move.next_state == state and move.state in drafts for move in workflow.transitions)
	return leads_on and not submitting


def badge_state(docstatus: int, state: str | None) -> str | None:
	"""The state to show in place of the order's status: only one it waits in, past the first."""
	workflow = selling._workflow(SALES_ORDER) if state else None
	if not workflow or state == workflow.states[0].state:
		return None
	return state if is_waiting(workflow, state, docstatus) else None


def for_me() -> list[str]:
	"""The orders that wait for the user: they can approve, reject or otherwise move them on now. Not the
	drafts, which wait for whoever writes them."""
	workflow = selling._workflow(SALES_ORDER)
	if not workflow or not workflow.states or not frappe.has_permission(SALES_ORDER, "read"):
		return []
	roles = frappe.get_roles()
	mine = {move.state for move in workflow.transitions if move.allowed in roles}
	waiting = [
		row.state
		for row in workflow.states[1:]
		if row.state in mine and is_waiting(workflow, row.state, row.doc_status)
	]
	if not waiting:
		return []
	names = frappe.get_list(
		SALES_ORDER,
		filters={workflow.workflow_state_field: ["in", waiting], "docstatus": ["<", 2]},
		pluck="name",
		limit_page_length=0,
	)
	# a step's condition and who made the order count too
	return [doc.name for doc in _loaded(names, workflow) if _is_for_me(doc, workflow)]


def _loaded(names: list[str], workflow) -> list:
	"""The orders to try the workflow's conditions on: read at once and without their items, which take
	most of the time, unless a condition looks at those. The menu's count asks this every few minutes."""
	if not names:
		return []
	conditions = " ".join(move.condition or "" for move in workflow.transitions)
	if any(re.search(rf"\b{field.fieldname}\b", conditions) for field in _tables()):
		return [frappe.get_doc(SALES_ORDER, name) for name in names]
	rows = frappe.get_all(SALES_ORDER, filters={"name": ["in", names]}, fields=["*"])
	return [frappe.get_doc({"doctype": SALES_ORDER, **row}) for row in rows]


def _tables():
	return frappe.get_meta(SALES_ORDER).get_table_fields()


def _is_for_me(doc, workflow) -> bool:
	state = state_of(doc, workflow)
	return is_waiting(workflow, state, doc.docstatus) and bool(_own_moves(doc, workflow, state))


# --- the steps --------------------------------------------------------------------------------------


def _moves(doc, workflow, state: str) -> list:
	"""The steps the workflow has from the state for this order, whoever takes them."""
	return [move for move in workflow.transitions if move.state == state and _applies(move, doc)]


def _applies(move, doc) -> bool:
	try:
		return bool(is_transition_condition_satisfied(move, doc))
	except Exception:
		# a condition that can't be worked out: Desk doesn't offer the step either
		return False


def _own_moves(doc, workflow, state: str) -> list:
	"""The steps the user may take now."""
	if doc.docstatus.is_cancelled():
		return []
	roles = frappe.get_roles()
	user = frappe.session.user
	status = {row.state: cint(row.doc_status) for row in workflow.states}
	rows = {}
	for move in _moves(doc, workflow, state):
		if move.allowed not in roles or not has_approval_access(user, doc, move):
			continue
		after = status.get(move.next_state, 0)
		needs = "write" if after == doc.docstatus else "cancel" if after == 2 else "submit"
		if doc.has_permission(needs):
			rows.setdefault(move.action, move)
	return list(rows.values())


def _roles(moves) -> list[str]:
	return list(dict.fromkeys(move.allowed for move in moves))


def _shown(doc, workflow, move) -> dict:
	after = next((cint(row.doc_status) for row in workflow.states if row.state == move.next_state), 0)
	waits = is_waiting(workflow, move.next_state, after)
	return {
		"action": move.action,
		"kind": _kind(move.action),
		"next_state": move.next_state,
		"next_roles": _roles(_moves(doc, workflow, move.next_state)) if waits else [],
		"submits": after == 1 and doc.docstatus.is_draft(),
		"cancels": after == 2,
		"reasons": _reasons(doc, move.action),
	}


def _reasons(doc, action: str) -> list[str] | None:
	"""The reasons to pick from, when the step needs one."""
	field = doc.meta.get_field(REASON)
	if action != CANCEL_REQUEST or not field or field.fieldtype != "Link":
		return None
	enabled = {"enabled": 1} if frappe.get_meta(field.options).has_field("enabled") else {}
	names = frappe.get_all(field.options, filters=enabled, pluck="name", order_by="name")
	return sorted(names, key=lambda name: name == OTHER)


def act(name: str, action: str, state: str, note: str | None = None, reason: str | None = None):
	"""Take the order one step. ``state``: where the user saw it, so nobody approves a later step by
	mistake."""
	doc = frappe.get_doc(SALES_ORDER, name, for_update=True)
	doc.check_permission("read")
	workflow = selling._workflow(SALES_ORDER)
	if not workflow:
		frappe.throw(_("Sales orders have no workflow here."))
	if state_of(doc, workflow) != state:
		frappe.throw(_("Someone moved this order on after you opened it. Open it again."))
	if action not in [move.action for move in _own_moves(doc, workflow, state)]:
		frappe.throw(_("You can't do this step: {0}.").format(_(action)), frappe.PermissionError)
	note = cstr(note).strip()
	reasons = _reasons(doc, action)
	if reasons is not None:
		if reason not in reasons:
			frappe.throw(_("Pick a reason."))
		if reason == OTHER and not note:
			frappe.throw(_("Write why, as the reason is Other."))
		doc.update({REASON: reason, REMARKS: note})
		doc.save()
	apply_workflow(doc, action)
	if note and reasons is None:
		doc.add_comment("Comment", frappe.utils.escape_html(note))


# --- what happened ----------------------------------------------------------------------------------


def _history(doc, workflow) -> list[dict]:
	"""Newest first: who made the order, each step of its workflow, and the comments on it."""
	rows = frappe.get_all(
		"Comment",
		filters={
			"reference_doctype": SALES_ORDER,
			"reference_name": doc.name,
			"comment_type": ["in", ("Workflow", "Comment")],
		},
		fields=["comment_type", "content", "owner", "creation"],
		order_by="creation asc",
	)
	people = full_names({doc.owner, *(row.owner for row in rows)})
	found = [{"kind": "created", "title": _("Order made"), "time": doc.creation, "user": doc.owner}]
	before = workflow.states[0].state if workflow and workflow.states else None
	for row in rows:
		text = html.unescape(strip_html(row.content or "")).strip()
		if row.comment_type == "Workflow":
			found.append({**_step(workflow, before, text), "time": row.creation, "user": row.owner})
			before = text
			continue
		last = found[-1]
		own = last.get("state") and not last.get("text") and last["user"] == row.owner
		if own and row.creation - last["time"] < TOGETHER:
			last["text"] = text
		elif text:
			found.append(
				{
					"kind": "comment",
					"title": _("Comment"),
					"text": text,
					"time": row.creation,
					"user": row.owner,
				}
			)
	_add_reason(doc, found)
	for row in found:
		user = row.pop("user")
		row["by"] = people.get(user) or user
	return found[::-1]


def _step(workflow, before: str | None, state: str) -> dict:
	"""Frappe keeps only the state a step led to: the step is the one between the two states."""
	moves = workflow.transitions if workflow else []
	move = next((row for row in moves if row.state == before and row.next_state == state), None)
	if not move:
		return {"kind": "step", "title": _("Moved to {0}").format(_(state)), "state": state, "role": None}
	return {"kind": _kind(move.action), "title": past(move.action), "state": state, "role": move.allowed}


def _add_reason(doc, found: list[dict]):
	"""The cancellation's reason, under the request it came with (the order keeps the last one only)."""
	why = ": ".join(filter(None, (cstr(doc.get(REASON)), cstr(doc.get(REMARKS)).strip())))
	asked = [row for row in found if row["title"] == past(CANCEL_REQUEST)]
	if why and asked:
		asked[-1]["text"] = why


def _kind(action: str) -> str:
	if re.search(r"\breject", action, re.I):
		return "rejected"
	return "approved" if re.search(r"\bapprove", action, re.I) else "step"


def past(action: str) -> str:
	""" "Approve" as "Approved", "Reject Cancellation" as "Cancellation rejected", "Send for T&A" as "Sent
	for T&A"; any other step in its own words."""
	first, _space, rest = action.partition(" ")
	done = PAST.get(first.lower())
	if not done:
		return _(action)
	if rest and first.lower() != "send":
		return f"{rest} {done}"
	return f"{done.capitalize()} {rest}".strip()
