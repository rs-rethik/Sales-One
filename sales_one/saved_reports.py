"""The reports a user built and kept. Each is the user's own: nobody else lists, opens or changes it."""

import json

import frappe
from frappe import _

from sales_one.report_recipe import Recipe

DOCTYPE = "Sales One Report"
MAX_REPORTS = 200


def listed(user: str) -> list[dict]:
	return frappe.get_all(
		DOCTYPE,
		filters={"user": user},
		fields=["name", "title", "ref_doctype", "modified"],
		order_by="title asc",
	)


def recipe(name: str, user: str) -> dict:
	return json.loads(_own(name, user).recipe)


def save(user: str, asked: dict | str, title: str, name: str | None = None) -> dict:
	"""Keep a report under this title: a new one, or in place of the user's own ``name``."""
	title = (title or "").strip()[:140]
	if not title:
		frappe.throw(_("Give the report a name."))
	clean = {**Recipe(asked, user).clean, "title": title}
	if name:
		doc = _own(name, user)
	else:
		if frappe.db.count(DOCTYPE, {"user": user}) >= MAX_REPORTS:
			frappe.throw(_("You have {0} saved reports. Delete one first.").format(MAX_REPORTS))
		doc = frappe.new_doc(DOCTYPE)
		doc.user = user
	doc.update({"title": title, "ref_doctype": clean["doctype"], "recipe": json.dumps(clean)})
	# the role has no right to the doctype itself: the owner is checked here
	doc.save(ignore_permissions=True)
	return {"name": doc.name, "title": doc.title, "recipe": clean}


def delete(name: str, user: str):
	_own(name, user).delete(ignore_permissions=True)


def _own(name: str, user: str):
	if not frappe.db.exists(DOCTYPE, {"name": name, "user": user}):
		frappe.throw(_("This report isn't one of yours, or it was deleted."), frappe.DoesNotExistError)
	return frappe.get_doc(DOCTYPE, name)
