from contextlib import contextmanager
from unittest.mock import patch

import frappe


def make_user(email: str, *roles: str) -> str:
	if not frappe.db.exists("User", email):
		frappe.get_doc(
			{"doctype": "User", "email": email, "first_name": email.split("@")[0], "send_welcome_email": 0}
		).insert(ignore_permissions=True)
	frappe.get_doc("User", email).add_roles(*roles)
	return email


@contextmanager
def ai_answers(answer: dict):
	"""Sales One's AI, set up and answering with this JSON, without a paid call."""
	with (
		patch("sales_one.ai.is_set_up", return_value=True),
		patch("sales_one.ai.complete_json", return_value=answer) as ai,
	):
		yield ai
