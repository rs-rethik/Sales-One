"""How many rows a list reads at a time. The person picks it under the list, as in Frappe's own."""

from frappe.utils import cint

MAX_ROWS = 2500


def page_length(asked, usual: int) -> int:
	"""The number of rows asked for, up to ``MAX_ROWS``, or the list's usual page when none is."""
	asked = cint(asked)
	return min(asked, MAX_ROWS) if asked > 0 else usual
