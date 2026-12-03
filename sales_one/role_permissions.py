"""What the Sales One roles may do, as Frappe role permissions (Custom DocPerm rows).

The three roles get the same doctype rights; which records a user reaches is decided by the Sales
Person and CRM Territory trees (sales_one/scope.py). Only rows for these roles are added: no other
role's row is changed. On a doctype that still uses its standard permissions, Frappe first copies
those into Custom DocPerm, with the same rights.
"""

import frappe
from frappe.permissions import setup_custom_perms

ROLES = ("Sales One User", "Sales One Regional Manager", "Sales One Manager")
RIGHTS = ("read", "write", "create")
# no delete, submit, export, print, email, report or share for any Sales One role
ROLE_PERMISSIONS = {
	"CRM Lead": ("read", "write", "create"),
	"CRM Deal": ("read", "write", "create"),
	"CRM Task": ("read", "write", "create"),
	"FCRM Note": ("read", "write", "create"),
	"CRM Organization": ("read", "write", "create"),
	"Contact": ("read", "write", "create"),
	"Address": ("read", "create"),
	"Customer": ("read",),
	"Comment": ("read", "create"),
}
OFF = ("delete", "submit", "cancel", "amend", "report", "export", "import", "share", "print", "email")


def apply():
	"""Make the roles and their permission rows. Safe to run again: existing rows are left alone."""
	for role in ROLES:
		if not frappe.db.exists("Role", role):
			frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": 0}).insert(
				ignore_permissions=True  # set-up, run by a patch or the installer
			)
		elif frappe.db.get_value("Role", role, "desk_access"):
			# Sales One roles open the app, not Desk; a user's Desk access comes from their other roles
			role_doc = frappe.get_doc("Role", role)
			role_doc.desk_access = 0
			role_doc.save(ignore_permissions=True)
	for doctype, rights in ROLE_PERMISSIONS.items():
		if not frappe.db.exists("DocType", doctype):
			continue  # an app that isn't installed
		setup_custom_perms(doctype)
		for role in ROLES:
			_add(doctype, role, rights)
		frappe.clear_cache(doctype=doctype)


def _add(doctype: str, role: str, rights: tuple[str, ...]):
	if frappe.db.exists("Custom DocPerm", {"parent": doctype, "role": role, "permlevel": 0, "if_owner": 0}):
		return
	row = {
		"doctype": "Custom DocPerm",
		"parent": doctype,
		"parenttype": "DocType",
		"parentfield": "permissions",
	}
	row.update({"role": role, "permlevel": 0, "if_owner": 0})
	row.update({right: int(right in rights) for right in RIGHTS})
	row.update(dict.fromkeys(OFF, 0))
	frappe.get_doc(row).insert(ignore_permissions=True)  # set-up, run by a patch or the installer
