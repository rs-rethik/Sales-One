"""Sales One roles get their own rights on leads, deals and the records around them, so access no
longer depends on a Desk role (sales_one/role_permissions.py)."""

from sales_one.role_permissions import apply


def execute():
	apply()
