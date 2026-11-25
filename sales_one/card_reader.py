"""Read a business card photo into contact fields, for the Sales One capture form.

The photo goes to Claude through Pranera Connect's AI settings (its key, model and address checks in
periskope_connector/ai/classifier.py), so Sales One keeps no AI key of its own. The salesperson checks
every field before saving; nothing is created from the reading alone.
"""

import base64
import json

import frappe
from frappe import _

FIELDS = ("name", "company", "designation", "mobile", "email", "city", "address", "gstin")
IMAGE_TYPES = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp"}
MAX_BYTES = 5 * 1024 * 1024
PROMPT = (
	"This is a photo of a business card from an Indian textile or garment business. Read it and reply "
	"with ONLY one JSON object, no other text, with these keys: name (the person), company, designation, "
	"mobile (the mobile number, digits only, with country code if printed), email, city, address (one "
	"line), gstin (15 characters, only if printed). Use an empty string for anything not on the card. "
	"Do not guess."
)


class CardReaderUnavailable(frappe.ValidationError):
	pass


def read(file_url: str) -> dict:
	file = _own_image(file_url)
	client, model = _ai()
	content = file.get_content()
	if len(content) > MAX_BYTES:
		frappe.throw(_("The card photo is larger than 5 MB. Take it again closer to the card."))
	import anthropic

	try:
		response = _ask(client, model, file, content)
	except anthropic.AuthenticationError as e:
		frappe.log_error("Sales One card reading", str(e))
		frappe.throw(
			_("Card reading isn't set up: Pranera Connect's AI key was refused. Type the details for now.")
		)
	except anthropic.APIError as e:
		frappe.log_error("Sales One card reading", str(e))
		frappe.throw(_("The card couldn't be read just now. Type the details, or try again in a minute."))
	text = "".join(block.text for block in response.content if getattr(block, "type", "") == "text")
	return _fields(text)


def _ask(client, model: str, file, content: bytes):
	return client.messages.create(
		model=model,
		max_tokens=600,
		messages=[
			{
				"role": "user",
				"content": [
					{
						"type": "image",
						"source": {
							"type": "base64",
							"media_type": IMAGE_TYPES[_extension(file.file_name)],
							"data": base64.b64encode(content).decode(),
						},
					},
					{"type": "text", "text": PROMPT},
				],
			}
		],
	)


def available() -> bool:
	try:
		_ai()
	except CardReaderUnavailable:
		return False
	return True


def _ai():
	"""Pranera Connect's Claude client and model, or CardReaderUnavailable with the reason."""
	if "periskope_connector" not in frappe.get_installed_apps():
		raise CardReaderUnavailable(_("Card reading needs Pranera Connect's AI settings."))
	from periskope_connector.ai import classifier

	settings = classifier.get_settings()
	model = getattr(settings, "ai_model", None) or classifier.DEFAULT_MODEL
	if classifier.uses_jarvis(settings) or not classifier.is_claude(model):
		raise CardReaderUnavailable(_("Card reading needs a Claude model in Pranera Connect's AI settings."))
	if not settings.get_password("anthropic_api_key", raise_exception=False):
		raise CardReaderUnavailable(_("Card reading needs the AI key in Pranera Connect's settings."))
	return classifier._client(settings), model  # Pranera Connect's own client builder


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


def _fields(text: str) -> dict:
	"""The JSON object in the reply, with only the expected keys as short strings."""
	start, end = text.find("{"), text.rfind("}")
	try:
		values = json.loads(text[start : end + 1]) if start != -1 and end > start else {}
	except ValueError:
		values = {}
	if not isinstance(values, dict):
		values = {}
	return {key: str(values.get(key) or "").strip()[:140] for key in FIELDS}
