"""A lead's open follow-ups move to the deal made from it, so the work goes on where the deal is.

CRM's conversion copies the lead's fields and products but leaves its tasks on the lead, which is then
closed: the deal would start with no next step. This runs on every new deal made from a lead, by Sales
One's conversion, Pranera CRM's wizard or CRM's own form alike.
"""

import frappe

from sales_one.activity import DEAL, LEAD
from sales_one.pipeline import OPEN_TASK


def move_from_lead(doc, method=None):
	"""CRM Deal after_insert."""
	if not doc.get("lead"):
		return
	task = frappe.qb.DocType("CRM Task")
	# one update, not a save per task: CRM Task's own hooks look only at its assignee, not at what the
	# task is for; it runs for the system, as part of the conversion the user was allowed to make
	(
		frappe.qb.update(task)
		.set(task.reference_doctype, DEAL)
		.set(task.reference_docname, doc.name)
		.where(
			(task.reference_doctype == LEAD)
			& (task.reference_docname == doc.lead)
			& task.status.isin(OPEN_TASK)
		)
	).run()
