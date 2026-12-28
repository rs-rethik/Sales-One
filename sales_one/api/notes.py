"""Notes API for the Sales One app. The work is in sales_one/notes.py."""

import frappe
from frappe.rate_limiter import rate_limit

from sales_one import access, notes


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=30, seconds=60, user_based=True, ip_based=False)  # an office shares one address
def save_note(
	text: str | None = None,
	reference_doctype: str | None = None,
	reference_docname: str | None = None,
	seconds: int | str = 0,
) -> dict:
	"""A new note. A recording comes in the same request, as the form's file "voice"."""
	_require("create")
	sent = frappe.request.files.get("voice") if frappe.request else None
	# one byte over the limit is enough to know it is too large
	voice = sent.stream.read(notes.MAX_BYTES + 1) if sent else None
	return notes.save(text, reference_doctype, reference_docname, voice, seconds)


@frappe.whitelist(methods=["POST"])
def file_note(note: str | int, reference_doctype: str, reference_docname: str) -> dict:
	_require("write")
	return notes.file_under(str(note), reference_doctype, reference_docname)


@frappe.whitelist(methods=["GET"])
def my_notes(start: int | str = 0, unfiled: int | str = 0) -> dict:
	_require("read")
	return notes.mine(max(int(start), 0), bool(int(unfiled)))


@frappe.whitelist(methods=["GET"])
def voice(note: str | int):
	"""The note's recording; notes.voice checks the user may open the note."""
	_require("read")
	return notes.voice(str(note))


def _require(right: str):
	access.require_user()
	frappe.has_permission(notes.NOTE, right, throw=True)
