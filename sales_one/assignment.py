"""Who works on a lead: its owner and anyone else assigned to it.

- The owner is CRM's ``lead_owner``: the Sales Person the record belongs to. The record's Sales Person
  (``custom_sales_person``, on sites that have it) follows the owner, so reports count it for them.
- Others are CRM assignments (open ToDos), the same list CRM's own "Assigned to" shows. Everyone on it
  reaches the record in Sales One (scope.py counts an open ToDo).
"""

import frappe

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
