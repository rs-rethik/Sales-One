"""Sales One no longer has a check-in, a check-out or a work status: delete their records and doctypes.
Runs again without harm, because a doctype that is already gone is skipped."""

import frappe

DOCTYPES = ("Sales Check In", "Sales Status Change")


def execute():
	for doctype in DOCTYPES:
		if not frappe.db.exists("DocType", doctype):
			continue
		# Every row on purpose: the feature is gone. Neither doctype has hooks, child tables or links.
		# Frappe 15 keeps a deleted doctype's table, so the rows go first; `bench trim-tables` drops it.
		frappe.db.delete(doctype)
		frappe.delete_doc("DocType", doctype, ignore_missing=True, force=True)
