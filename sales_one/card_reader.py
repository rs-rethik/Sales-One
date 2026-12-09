"""Read a visiting card photo into contact fields, for the Sales One capture and lead forms.

The photo goes to Claude with Sales One's own AI key and model (sales_one/ai.py, Sales One Settings),
never Pranera Connect's. The Sales Person checks every field before saving; nothing is created from the
reading alone.
"""

import frappe
from frappe import _

from sales_one import ai

FIELDS = ("name", "company", "designation", "mobile", "email", "city", "address", "gstin")
IMAGE_TYPES = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp"}
MAX_BYTES = 5 * 1024 * 1024
FIELD_LENGTH = 140
PROMPT = (
	"The photo is a visiting card from an Indian textile or garment business. Read it into the JSON "
	"object: name (the person), company, designation, mobile (the mobile number, digits only, with the "
	"country code if printed), email, city, address (one line), gstin (15 characters, only if printed). "
	"Use an empty string for anything not on the card. Do not guess."
)
SCHEMA = {
	"type": "object",
	"properties": {field: {"type": "string"} for field in FIELDS},
	"required": list(FIELDS),
	"additionalProperties": False,
}


def available() -> bool:
	return ai.is_set_up()


def read(file_url: str) -> dict:
	file = _own_image(file_url)
	if not available():
		frappe.throw(_("Card reading isn't set up. Ask a manager to add the AI key in Sales One Settings."))
	content = file.get_content()
	if len(content) > MAX_BYTES:
		frappe.throw(_("The card photo is larger than 5 MB. Take it again closer to the card."))
	import anthropic

	try:
		values = ai.read_image_json(
			PROMPT, content, IMAGE_TYPES[_extension(file.file_name)], SCHEMA, max_tokens=600
		)
	except anthropic.AuthenticationError as e:
		frappe.log_error("Sales One card reading", str(e))
		frappe.throw(_("Card reading isn't set up: the AI key in Sales One Settings was refused."))
	except (anthropic.APIError, ValueError) as e:
		frappe.log_error("Sales One card reading", str(e))
		frappe.throw(_("The card couldn't be read just now. Type the details, or try again in a minute."))
	return _fields(values)


def _own_image(file_url: str):
	"""The File the user just uploaded: theirs, and an image."""
	name = file_url and frappe.db.get_value(
		"File", {"file_url": file_url, "owner": frappe.session.user}, "name"
	)
	if not name:
		frappe.throw(_("That card photo wasn't found among your uploads. Take the photo again."))
	file = frappe.get_doc("File", name)
	if _extension(file.file_name) not in IMAGE_TYPES:
		frappe.throw(
			_("The business card must be a photo (JPG, PNG or WebP), not {0}.").format(file.file_name)
		)
	return file


def _extension(file_name: str | None) -> str:
	return (file_name or "").rsplit(".", 1)[-1].lower()


def _fields(values) -> dict:
	"""Only the expected keys, as short strings."""
	if not isinstance(values, dict):
		values = {}
	return {key: str(values.get(key) or "").strip()[:FIELD_LENGTH] for key in FIELDS}
