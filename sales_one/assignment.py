"""Who works on a lead or deal: its owner and anyone else assigned to it.

- The owner is CRM's ``lead_owner`` / ``deal_owner``: the Sales Person the record belongs to. When it
  changes, Frappe CRM assigns and shares the record with the new owner, and the record's Sales Person
  (``custom_sales_person``, on sites that have it) follows, so reports count it for the new owner.
- Others are CRM assignments (open ToDos), the same list CRM's own "Assigned to" shows. Everyone on it
  reaches the record in Sales One (scope.py counts an open ToDo). Frappe CRM on its own makes the
  latest assignee the owner; here the chosen owner stays the owner.
- Changing either is for Regional Managers and above, and only for people they may give records to
  (``scope.assignees``). Someone assigned from outside their team stays as they are.
"""

import frappe
from frappe import _
from frappe.desk.form.assign_to import _add as add_assignment
from frappe.desk.form.assign_to import set_status

from sales_one import scope

SALES_PERSON_FIELD = "custom_sales_person"


def people(doctype: str, name: str) -> list[dict]:
	"""The owner first, then everyone else assigned, in the order they were assigned."""
	owner = frappe.db.get_value(doctype, name, scope.OWNER[doctype])
	users = list(dict.fromkeys([owner, *_assigned(doctype, name)]))
	users = [user for user in users if user]
	names = dict(
		frappe.get_all(
			"User", filters={"name": ["in", users or [""]]}, fields=["name", "full_name"], as_list=True
		)
	)
	return [{"name": user, "full_name": names.get(user) or user, "is_owner": user == owner} for user in users]


def _assigned(doctype: str, name: str) -> list[str]:
	return frappe.get_all(
		"ToDo",
		filters={"reference_type": doctype, "reference_name": name, "status": "Open"},
		pluck="allocated_to",
		order_by="creation asc",
	)


def assign(doctype: str, name: str, owner: str, users: list[str]) -> list[dict]:
	"""Make ``owner`` the record's owner and ``users`` the people assigned to it (the owner is always
	one of them). People left out are taken off. Returns the record's people."""
	if not scope.may_reassign():
		frappe.throw(
			_("Only a regional manager or a manager can choose who works on a record."),
			frappe.PermissionError,
		)
	doc = scope.doc(doctype, name, "write")
	if not owner:
		frappe.throw(_("Pick who owns this {0}.").format(_kind(doctype)))
	field = scope.OWNER[doctype]
	previous = doc.get(field)
	current = set(_assigned(doctype, name)) | ({previous} if previous else set())
	wanted = {user for user in users if user} | {owner}
	changed = (wanted ^ current) | ({owner} if owner != previous else set())
	allowed = {row.name for row in scope.assignees()}
	outside = sorted(changed - allowed)
	if outside:
		frappe.throw(
			_("{0} isn't someone you can give this to. Pick people from the list.").format(
				", ".join(frappe.utils.get_fullname(user) for user in outside)
			)
		)

	if owner != previous:
		_give(doc, owner)
	# assigned only after the scope check above; CRM itself assigns this way (crm_lead.assign_agent)
	# in the order they were picked, which is the order the record lists them
	added = [user for user in dict.fromkeys(users) if user in wanted - current - {owner}]
	if added:
		add_assignment({"assign_to": added, "doctype": doctype, "name": name}, ignore_permissions=True)
	removed = sorted(current - wanted)
	for user in removed:
		set_status(doctype, name, assign_to=user, status="Cancelled", ignore_permissions=True)
	_keep_owner(doctype, name, owner)
	_note(doc, previous, owner, added, removed)
	return people(doctype, name)


def _give(doc, owner: str):
	"""A new owner: CRM assigns and shares the record with them when it saves."""
	doc.set(scope.OWNER[doc.doctype], owner)
	if doc.meta.has_field(SALES_PERSON_FIELD):
		doc.set(SALES_PERSON_FIELD, scope.sales_person_of(owner) or doc.get(SALES_PERSON_FIELD))
	scope.save(doc)


def _keep_owner(doctype: str, name: str, owner: str):
	"""Frappe CRM makes the latest assignee the owner, and clears the owner when any assignment is
	taken off (crm/api/todo.py). Several people share a record here, so the chosen owner is put back,
	the same way CRM's hook wrote it: straight to the field, without saving the record again."""
	field = scope.OWNER[doctype]
	if frappe.db.get_value(doctype, name, field) != owner:
		frappe.db.set_value(doctype, name, field, owner, update_modified=False)


def _note(doc, previous: str | None, owner: str, added: list[str], removed: list[str]):
	"""One line on the record's timeline saying who changed what."""
	who = frappe.utils.get_fullname(frappe.session.user)
	me = frappe.session.user
	names = lambda users: ", ".join(  # noqa: E731
		_("themselves") if user == me else frappe.utils.get_fullname(user) for user in users
	)
	parts = []
	if owner != previous:
		parts.append(
			_("gave this to {0} (it was with {1})").format(
				frappe.utils.get_fullname(owner),
				frappe.utils.get_fullname(previous) if previous else _("nobody"),
			)
		)
	if added:
		parts.append(_("assigned {0}").format(names(added)))
	if removed:
		parts.append(_("took {0} off it").format(names(removed)))
	if parts:
		doc.add_comment("Info", _("{0} {1}.").format(who, "; ".join(parts)))


def _kind(doctype: str) -> str:
	return _("deal") if doctype == scope.DEAL else _("lead")
