"""The files of a deal or lead: attached to it, to its emails and comments, or sent in its WhatsApp
chat. A deal made from a lead has the lead's files too, as Frappe CRM's own page has.

Each kind keeps its own access rule, in the list (``of``) and again when a file is opened (``open_file``):
a file on the record follows File's rule; an email's needs the record in Frappe CRM, as the email does in
Activity; a comment's needs the record in Sales One; a chat's needs the chat in Pranera Connect."""

import io
import mimetypes
from urllib.parse import quote

import frappe
from frappe import _

from sales_one import chat, scope
from sales_one.activity import DEAL, LEAD

COMMUNICATION, COMMENT, MESSAGE = "Communication", "Comment", "Periskope Message"
LIMIT = 50
CHAT_LIMIT = 20
THUMB_PIXELS = 160
# what a browser shows without running anything in it; other types (HTML, SVG) are downloaded
SAFE_INLINE = ("image/png", "image/jpeg", "image/gif", "image/webp", "application/pdf", "text/plain")


def of(doctype: str, name: str) -> dict:
	"""``files``, newest first, and ``more_in_chat``: how many older ones only the chat has."""
	files = _own(doctype, name) + _sent_with(doctype, name)
	in_chat, more = _in_chat(doctype, name)
	files += in_chat
	files.sort(key=lambda f: str(f["creation"]), reverse=True)
	return {"files": files, "more_in_chat": more}


def _records(doctype: str, name: str) -> list[tuple[str, str]]:
	lead = frappe.db.get_value(DEAL, name, "lead") if doctype == DEAL else None
	if lead and frappe.has_permission(LEAD, "read", lead):
		return [(doctype, name), (LEAD, lead)]
	return [(doctype, name)]


def _own(doctype: str, name: str) -> list[dict]:
	out = []
	for on, on_name in _records(doctype, name):
		filters = {"attached_to_doctype": on, "attached_to_name": on_name, "is_folder": 0}
		# File's permission rule reads the user's shares of each doctype they can't open, about 70 queries,
		# and most records have no file: look for one first. The user's own list decides what they see.
		if not frappe.db.exists("File", filters):
			continue
		for file in frappe.get_list(
			"File",
			filters=filters,
			fields=["name", "file_name", "creation"],
			order_by="creation desc",
			limit_page_length=LIMIT,
		):
			out.append(_row(doctype, name, file, "Lead" if on != doctype else None))
	return out


def _sent_with(doctype: str, name: str) -> list[dict]:
	"""The attachments of its emails and comments; ``on`` is the email or comment, for Activity."""
	parents = {}
	kinds = [(COMMENT, {"comment_type": "Comment"}, "Comment")]
	if frappe.has_permission(doctype, "read", name):
		kinds.append((COMMUNICATION, {}, "Email"))
	for on, on_name in _records(doctype, name):
		for kind, extra, source in kinds:
			filters = {"reference_doctype": on, "reference_name": on_name, **extra}
			for parent in frappe.get_all(kind, filters=filters, pluck="name"):
				parents[parent] = (kind, source)
	if not parents:
		return []
	files = frappe.get_all(
		"File",
		filters={
			"attached_to_doctype": ["in", [COMMENT, COMMUNICATION]],
			"attached_to_name": ["in", list(parents)],
		},
		fields=["name", "file_name", "file_url", "creation", "attached_to_doctype", "attached_to_name"],
		order_by="creation desc",
		limit=LIMIT,
	)
	files = [f for f in files if parents[f.attached_to_name][0] == f.attached_to_doctype]
	# a signature's logo is part of the mail's text, not a file someone sent
	texts = {}
	if any(_is_image(f.file_name) for f in files):
		mails = {f.attached_to_name for f in files if f.attached_to_doctype == COMMUNICATION}
		texts = dict(
			frappe.get_all(
				COMMUNICATION, filters={"name": ["in", list(mails)]}, fields=["name", "content"], as_list=True
			)
		)
	return [
		{**_row(doctype, name, f, parents[f.attached_to_name][1]), "on": f.attached_to_name}
		for f in files
		if not (_is_image(f.file_name) and f.file_url and f.file_url in (texts.get(f.attached_to_name) or ""))
	]


def _in_chat(doctype: str, name: str) -> tuple[list[dict], int]:
	if not chat.has_inbox():
		return [], 0
	from periskope_connector import access

	field = {LEAD: "crm_lead", DEAL: "crm_deal"}[doctype]
	chats = [
		c
		for c in frappe.get_all("Periskope Chat", filters={field: name}, pluck="name")
		if access.can_see_chat(c)
	]
	if not chats:
		return [], 0
	rows, total = chat.files(chats, CHAT_LIMIT)
	names = {"image": _("Photo"), "video": _("Video")}
	files = []
	for row in rows:
		url = f"/api/method/periskope_connector.api.inbox.media?message={quote(row.name)}"
		files.append(
			{
				"name": row.name,
				"file_name": row.media_filename or names.get(row.message_type) or _("Document"),
				"creation": row.message_timestamp,
				"source": "WhatsApp",
				"url": url,
				"thumb": f"{url}&thumb=1" if row.message_type == "image" else None,
			}
		)
	return files, total - len(files)


def url_of(doctype: str, name: str, file: str) -> str:
	return (
		f"/api/method/sales_one.api.pipeline.open_file?doctype={quote(doctype)}"
		f"&name={quote(name)}&file={quote(file)}"
	)


def _row(doctype: str, name: str, file, source: str | None) -> dict:
	url = url_of(doctype, name, file.name)
	return {
		"name": file.name,
		"file_name": file.file_name or _("File"),
		"creation": file.creation,
		"source": source,
		"url": url,
		"thumb": f"{url}&thumb=1" if _is_image(file.file_name) else None,
	}


def _is_image(file_name: str | None) -> bool:
	kind = mimetypes.guess_type(file_name or "")[0] or ""
	return kind in SAFE_INLINE and kind.startswith("image/")


def open_file(doctype: str, name: str, file: str, thumb: bool = False):
	"""One of the record's files, to the user's browser."""
	scope.check_access(doctype, name)
	if not _belongs(doctype, name, file):
		frappe.throw(_("This file isn't on a lead or deal you can open."), frappe.PermissionError)
	send(frappe.get_doc("File", file), thumb)


def _belongs(doctype: str, name: str, file: str) -> bool:
	row = frappe.db.get_value("File", file, ["attached_to_doctype", "attached_to_name"])
	if not row or not all(row):
		return False
	on, on_name = row
	if (on, on_name) in _records(doctype, name):
		return bool(frappe.has_permission("File", "read", file))
	return on in (COMMENT, COMMUNICATION) and may_read(doctype, name, on, on_name)


def may_read(doctype: str, name: str, on: str, on_name: str) -> bool:
	"""Whether a comment or email (``on``) is the record's and the user may read it there."""
	fields = ["reference_doctype", "reference_name"] + (["comment_type"] if on == COMMENT else [])
	parent = frappe.db.get_value(on, on_name, fields, as_dict=True)
	if not parent or (parent.reference_doctype, parent.reference_name) not in _records(
		doctype, name
	):
		return False
	if on == COMMENT:
		return parent.comment_type == "Comment"
	return bool(frappe.has_permission(doctype, "read", name))


def send(doc, thumb: bool = False):
	"""The File as the answer: shown in the browser when that is safe, else downloaded."""
	content = doc.get_content()
	kind = mimetypes.guess_type(doc.file_name or "")[0] or "application/octet-stream"
	if thumb and _is_image(doc.file_name):
		content, kind = _small(content, kind)
	response = frappe.local.response
	response.filename = doc.file_name
	response.filecontent = content.encode() if isinstance(content, str) else content
	response.type = "download"
	response.content_type = kind
	safe = kind in SAFE_INLINE or kind.startswith(("video/", "audio/"))
	response.display_content_as = "inline" if safe else "attachment"


def _small(content: bytes, kind: str) -> tuple[bytes, str]:
	from PIL import Image, ImageOps

	try:
		with Image.open(io.BytesIO(content)) as image:
			image.draft("RGB", (THUMB_PIXELS * 2, THUMB_PIXELS * 2))  # a big JPEG: read it small
			image = ImageOps.exif_transpose(image)  # a phone photo keeps its upright position
			image.thumbnail((THUMB_PIXELS, THUMB_PIXELS))
			out = io.BytesIO()
			image.convert("RGB").save(out, "JPEG", quality=80)
			return out.getvalue(), "image/jpeg"
	except (OSError, ValueError, Image.DecompressionBombError):
		return content, kind


def add(doctype: str, name: str) -> dict:
	"""Attach the file being uploaded (Frappe's upload_file has read and checked it) to the record,
	privately. ``scope`` decides who may: CRM's own rule leaves out a regional manager."""
	scope.check_access(doctype, name, "write")
	content = getattr(frappe.local, "uploaded_file", None)
	if not content:
		frappe.throw(_("The file is empty. Pick another one."))
	file = frappe.get_doc(
		{
			"doctype": "File",
			"file_name": frappe.local.uploaded_filename,
			"attached_to_doctype": doctype,
			"attached_to_name": name,
			"is_private": 1,
			"content": content,
		}
	)
	file.insert(ignore_permissions=True)  # checked just above: role right and Sales One scope
	return {"name": file.name, "file_url": file.file_url}
