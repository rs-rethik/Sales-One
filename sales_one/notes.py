"""Notes a sales person types, dictates or records, kept on a lead, a deal or a customer.

A note is Frappe CRM's own FCRM Note, so it also shows in CRM. A voice recording is a private File
attached to the note; its name holds its length (voice-note-83s.webm), as a browser's recording often
doesn't say how long it is. A note can be saved for nobody and filed later from My notes.

Frappe CRM shows a note only to those its own rules let read the lead or deal, and a customer's note
only to its writer. Sales One shows a note to everyone who reaches its record (sales_one/scope.py) or may
read its customer, so notes and recordings are read here, after that check.
"""

import html
import re

import frappe
from frappe import _
from frappe.utils import cint, escape_html, strip_html

from sales_one import scope
from sales_one.activity import DEAL, LEAD
from sales_one.attention import SPEC
from sales_one.stage import deal_of

NOTE = "FCRM Note"
CUSTOMER = "Customer"
PAGE = 20
TEXT_LIMIT = 5000
TITLE_LIMIT = 80
MAX_SECONDS = 300
MAX_BYTES = 10 * 1024 * 1024
VOICE_NAME = re.compile(r"^voice-note-(\d+)s.*\.(webm|m4a|ogg)$")
VOICE_TYPES = {"webm": "audio/webm", "m4a": "audio/mp4", "ogg": "audio/ogg"}


def save(text: str | None, doctype: str | None, name: str | None, voice: bytes | None, seconds=0) -> dict:
	"""A new note, with its recording if there is one. Both are saved, or neither."""
	text = (text or "").strip()
	if not text and not voice:
		frappe.throw(_("Type a note or record one."))
	if len(text) > TEXT_LIMIT:
		frappe.throw(_("The note is too long. Keep it under {0} letters.").format(TEXT_LIMIT))
	extension = _voice_extension(voice) if voice else None
	_check_record(doctype, name)
	note = frappe.get_doc(
		{
			"doctype": NOTE,
			"title": _title(text),
			"content": "<br>".join(escape_html(line) for line in text.splitlines()),
			"reference_doctype": doctype or None,
			"reference_docname": name or None,
		}
		# the create right is checked by the caller and the record just above, by Sales One's scope
	).insert(ignore_permissions=True)
	if voice:
		length = min(max(cint(seconds), 1), MAX_SECONDS)
		frappe.get_doc(
			{
				"doctype": "File",
				"file_name": f"voice-note-{length}s.{extension}",
				"content": voice,
				"is_private": 1,
				"attached_to_doctype": NOTE,
				"attached_to_name": note.name,
			}
		).insert(ignore_permissions=True)  # goes with the note above
	return {"name": str(note.name)}


def file_under(note: str, doctype: str | None, name: str | None) -> dict:
	"""Put the user's own note on a lead, deal or customer, or move it to another."""
	if not (doctype and name):
		frappe.throw(_("Pick the customer, lead or deal the note is for."))
	doc = frappe.get_doc(NOTE, note) if frappe.db.exists(NOTE, note) else None
	if not doc or doc.owner != frappe.session.user:
		frappe.throw(_("You can move only your own notes."), frappe.PermissionError)
	_check_record(doctype, name)
	doc.reference_doctype, doc.reference_docname = doctype, name
	doc.save(ignore_permissions=True)  # the user's own note, and a record they reach
	return _shown([_row(doc)])[0]


def mine(start: int = 0, unfiled: bool = False) -> dict:
	"""One page of the notes the user made, newest first."""
	filters = {"owner": frappe.session.user}
	if unfiled:
		filters["reference_docname"] = ["is", "not set"]
	rows = frappe.get_all(
		NOTE, filters=filters, fields=FIELDS, order_by="creation desc", start=start, limit=PAGE + 1
	)
	return {"rows": _shown(rows[:PAGE]), "more": len(rows) > PAGE}


def of_customer(customer: str) -> list[dict]:
	"""A customer's latest notes. The caller has checked the user may read the customer."""
	rows = frappe.get_all(
		NOTE,
		filters={"reference_doctype": CUSTOMER, "reference_docname": customer},
		fields=FIELDS,
		order_by="creation desc",
		limit=PAGE,
	)
	return _shown(rows)


def voices(names: list[str]) -> dict[str, int]:
	"""{note: seconds} for the notes that have a recording. The notes' names are text, as File keeps them."""
	return {row.attached_to_name: int(VOICE_NAME.match(row.file_name)[1]) for row in _voice_files(names)}


def voice(note: str):
	"""A note's recording, as a response a phone can play and seek in."""
	from frappe.utils.response import send_private_file

	row = frappe.db.get_value(
		NOTE, note, ["name", "owner", "reference_doctype", "reference_docname"], as_dict=True
	)
	# a note the user may not read and one that isn't there give the same answer
	files = _voice_files([str(row.name)]) if row and _can_read(row) else []
	if not files:
		frappe.throw(_("This recording isn't there, or you can't open it."), frappe.PermissionError)
	response = send_private_file(files[0].file_url.split("/private", 1)[1])
	# by its name a recording can pass for a video, which some phones then don't play
	response.headers["Content-Type"] = VOICE_TYPES[VOICE_NAME.match(files[0].file_name)[2]]
	return response


FIELDS = ["name", "title", "content", "creation", "owner", "reference_doctype", "reference_docname"]


def _row(doc) -> frappe._dict:
	return frappe._dict({field: doc.get(field) for field in FIELDS})


def _shown(rows: list) -> list[dict]:
	"""The notes as plain text, each with its recording's length and what it is about."""
	lengths = voices([str(row.name) for row in rows])
	names = _record_titles(rows)
	shown = []
	for row in rows:
		text = plain_text(row.content)
		shown.append(
			{
				"name": str(row.name),
				"title": own_title(row.title, text),
				"text": text,
				"time": str(row.creation),
				"by": frappe.utils.get_fullname(row.owner),
				"voice": lengths.get(str(row.name)),
				"record": names.get((row.reference_doctype, row.reference_docname)),
			}
		)
	return shown


def own_title(title: str | None, text: str) -> str:
	"""The title, unless it only repeats the start of the text, as the one `save` makes does."""
	title = title or ""
	return "" if " ".join(text.split()).startswith(title.rstrip("…")) else title


def plain_text(content: str | None) -> str:
	text = re.sub(r"<br\s*/?>|</p>|</div>", "\n", content or "", flags=re.I)
	return html.unescape(strip_html(text)).strip()


def _record_titles(rows: list) -> dict:
	wanted = {}
	for row in rows:
		if row.reference_docname and row.reference_doctype in (LEAD, DEAL, CUSTOMER):
			wanted.setdefault(row.reference_doctype, set()).add(row.reference_docname)
	found = {}
	for doctype, names in wanted.items():
		fields = ["customer_name"] if doctype == CUSTOMER else list(SPEC[doctype]["title"])
		for record in frappe.get_all(
			doctype, filters={"name": ["in", list(names)]}, fields=["name", *fields]
		):
			title = next((record.get(f) for f in fields if record.get(f)), record.name)
			found[(doctype, record.name)] = {"doctype": doctype, "name": record.name, "title": title}
	return found


def _voice_files(names: list[str]) -> list:
	if not names:
		return []
	rows = frappe.get_all(
		"File",
		filters={
			"attached_to_doctype": NOTE,
			"attached_to_name": ["in", names],
			"is_private": 1,
			"file_name": ["like", "voice-note-%"],
		},
		fields=["attached_to_name", "file_name", "file_url"],
		order_by="creation asc",
	)
	return [
		row
		for row in rows
		if VOICE_NAME.match(row.file_name) and (row.file_url or "").startswith("/private/files/")
	]


def _can_read(note) -> bool:
	if note.owner == frappe.session.user:
		return True
	doctype, name = note.reference_doctype, note.reference_docname
	if not name:
		return False
	if doctype == CUSTOMER:
		return bool(frappe.db.exists(CUSTOMER, name) and frappe.has_permission(CUSTOMER, "read", name))
	if doctype == LEAD and deal_of(name):
		return True  # a deal's activity shows its lead's notes too
	return scope.can(doctype, name)


def _check_record(doctype: str | None, name: str | None):
	if not doctype and not name:
		return
	if doctype in (LEAD, DEAL) and name:
		scope.check_access(doctype, name)
	elif doctype == CUSTOMER and name:
		if not (frappe.db.exists(CUSTOMER, name) and frappe.has_permission(CUSTOMER, "read", name)):
			frappe.throw(_("You can't open this customer. Pick another."), frappe.PermissionError)
	else:
		frappe.throw(_("A note goes on a customer, a lead or a deal."))


def _title(text: str) -> str:
	if not text:
		return _("Voice note")
	line = " ".join(text.splitlines()[0].split())
	return line if len(line) <= TITLE_LIMIT else line[: TITLE_LIMIT - 1].rstrip() + "…"


def _voice_extension(voice: bytes) -> str:
	"""From the sound itself, not from the name the phone gave it."""
	if len(voice) > MAX_BYTES:
		frappe.throw(_("The recording is too large. Keep it under 5 minutes."))
	if voice[:4] == b"\x1aE\xdf\xa3":
		return "webm"
	if voice[4:8] == b"ftyp":
		return "m4a"
	if voice[:4] == b"OggS":
		return "ogg"
	frappe.throw(_("This recording can't be used. Record it again."))
