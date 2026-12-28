"""The welcome email for a lead that came from a Meta (Facebook or Instagram) ad.

CRM's lead sync makes the lead and gives it a `facebook_lead_id` and the `facebook_form_id` of its Lead
Sync Source. Only such a lead gets the email: not one typed in, and not one from a data import, even
with those fields filled. The document hook only queues a job:
an error in the hook would make the sync count the lead as failed. The job sends the email from the
Email Account chosen in Sales One Settings and keeps a copy on the lead. The copy is an "Automated
Message", so a lead that only got this email still counts as new (sales_one/activity.py).

The text and layout are in templates/emails/meta_lead_welcome.html and .txt."""

from email.utils import formataddr

import frappe
from frappe import _
from frappe.utils import validate_url
from frappe.utils.jinja import get_email_from_template

SETTINGS = "Sales One Settings"
LEAD = "CRM Lead"
SYNC_SOURCE = "Lead Sync Source"
TEMPLATE = "meta_lead_welcome"
AUTOMATED = "Automated Message"
SENDER_NAME = "Flextra | Pranera"
SUBJECT = "Thank you for your interest in Flextra"
LINKS = {
	"catalogue_url": "meta_email_catalogue_url",
	"brand_video_url": "meta_email_brand_video_url",
	"sales_kit_video_url": "meta_email_sales_kit_video_url",
}


def on_lead_insert(doc, method=None):
	"""CRM Lead ``after_insert``. The settings are read in the job, so this can't stop the lead."""
	if frappe.flags.in_import:  # old Meta leads brought in from a file
		return
	if doc.get("facebook_lead_id") and doc.get("facebook_form_id") and doc.email:
		frappe.enqueue(
			"sales_one.meta_lead_email.send", queue="short", enqueue_after_commit=True, lead=doc.name
		)


def send(lead: str):
	"""Send the welcome email to this lead, if it is on in Sales One Settings."""
	settings = frappe.get_cached_doc(SETTINGS)
	if not settings.get("meta_email_enabled"):  # .get: the field isn't there until migrate adds it
		return
	row = frappe.db.get_value(
		LEAD, lead, ["email", "first_name", "lead_name", "facebook_form_id"], as_dict=True
	)
	if not row or not row.email or not is_synced_form(row.facebook_form_id):
		return
	address = sender_address(settings.meta_email_account)
	subject = settings.meta_email_subject or SUBJECT
	sender_name = settings.meta_email_sender_name or SENDER_NAME
	args = {key: settings.get(field) for key, field in LINKS.items()}
	# without a first name CRM fills lead_name with the organization or the email address
	args["lead_name"] = row.lead_name if row.first_name else _("Customer")

	copy = _keep_copy(lead, row.email, subject, address, sender_name, args)
	frappe.sendmail(
		recipients=[row.email],
		sender=formataddr((sender_name, address)),
		subject=subject,
		template=TEMPLATE,
		args={**args, "sending": True},
		reference_doctype=LEAD,
		reference_name=lead,
		# the customer's reply finds the lead through these two
		communication=copy.name,
		message_id=copy.message_id,
	)


def is_synced_form(form: str | None) -> bool:
	"""Whether CRM's lead sync reads this Meta lead form."""
	return bool(form and frappe.db.exists(SYNC_SOURCE, {"type": "Facebook", "facebook_lead_form": form}))


def _keep_copy(lead: str, to: str, subject: str, address: str, sender_name: str, args: dict):
	from frappe.core.doctype.communication.email import _make

	# _make skips Communication permissions on purpose: this is the system's own email
	made = _make(
		doctype=LEAD,
		name=lead,
		subject=subject,
		content=get_email_from_template(TEMPLATE, args)[0],
		sender=address,
		sender_full_name=sender_name,
		recipients=[to],
		communication_type=AUTOMATED,
		add_signature=False,
		send_email=False,
	)
	return frappe.db.get_value("Communication", made["name"], ["name", "message_id"], as_dict=True)


def sender_address(account: str | None) -> str:
	"""The address of an Email Account that can send. Frappe would quietly use the default account."""
	found = account and frappe.db.get_value(
		"Email Account", account, ["email_id", "enable_outgoing"], as_dict=True
	)
	if not found or not found.enable_outgoing:
		frappe.throw(_("The welcome email for Meta leads needs an Email Account that can send mail."))
	return found.email_id


def validate_settings(settings):
	"""Sales One Settings: the email is on only with a working sender and all its links."""
	enabled = settings.get("meta_email_enabled")  # .get: the field isn't there until migrate adds it
	for field in LINKS.values():
		label = _(settings.meta.get_label(field))
		if settings.get(field) and not validate_url(settings.get(field), valid_schemes=("http", "https")):
			frappe.throw(_("{0} must be a web link that starts with https://").format(label))
		if enabled and not settings.get(field):
			frappe.throw(_("Add the {0} before you turn on the welcome email.").format(label))
	if enabled:
		sender_address(settings.meta_email_account)
