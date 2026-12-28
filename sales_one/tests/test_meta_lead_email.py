import re
from email import message_from_string, policy
from pathlib import Path
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils.jinja import get_email_from_template

from sales_one import activity, meta_lead_email

SENDER = "so-test-flextra@example.com"
OTHER_SENDER = "so-test-flextra-new@example.com"
CUSTOMER = "so-test-meta-lead@example.com"
FORM = "so-test-form"
LINKS = {
	"meta_email_catalogue_url": "https://drive.example.com/file/d/1/view?usp=sharing&x=1",
	"meta_email_brand_video_url": "https://video.example.com/brand",
	"meta_email_sales_kit_video_url": "https://video.example.com/kit",
}


def make_account(name: str, address: str) -> str:
	if not frappe.db.exists("Email Account", name):
		# inserted as is: the account's own checks would try to log in to a mail server
		frappe.get_doc(
			{
				"doctype": "Email Account",
				"email_account_name": name,
				"email_id": address,
				"enable_outgoing": 1,
			}
		).db_insert()
	return name


def make_sync_source():
	# inserted as is: the source's own insert would call Facebook
	frappe.get_doc(
		{"doctype": "Lead Sync Source", "name": "SO Test Meta", "type": "Facebook", "facebook_lead_form": FORM}
	).db_insert()


class TestMetaLeadEmail(FrappeTestCase):
	def setUp(self):
		frappe.db.savepoint("meta_lead_email_test")
		self.account = make_account("SO Test Flextra", SENDER)
		self.other = make_account("SO Test Flextra New", OTHER_SENDER)
		make_sync_source()
		self.settings = frappe.get_single("Sales One Settings")
		self.settings.update({"meta_email_enabled": 1, "meta_email_account": self.account, **LINKS})
		self.settings.meta_email_sender_name = self.settings.meta_email_subject = None
		self.save()

	def tearDown(self):
		frappe.db.rollback(save_point="meta_lead_email_test")
		frappe.clear_document_cache("Sales One Settings", "Sales One Settings")

	def save(self):
		self.settings.flags.ignore_mandatory = True
		self.settings.save(ignore_permissions=True)

	def make_lead(self, **values):
		values = {
			"first_name": "Asha",
			"organization": "SO Test",
			"email": CUSTOMER,
			"facebook_lead_id": "so-test-1",
			"facebook_form_id": FORM,
			**values,
		}
		with patch("frappe.enqueue"):
			return frappe.get_doc({"doctype": "CRM Lead", **values}).insert(ignore_permissions=True)

	def queued(self, lead: str) -> list:
		return frappe.get_all(
			"Email Queue",
			filters={"reference_doctype": "CRM Lead", "reference_name": lead},
			fields=["name", "sender", "message", "communication", "message_id"],
		)

	def test_only_a_meta_lead_with_an_email_is_queued(self):
		cases = (
			({"facebook_lead_id": "1", "facebook_form_id": FORM, "email": CUSTOMER}, True),
			({"facebook_lead_id": None, "facebook_form_id": FORM, "email": CUSTOMER}, False),
			({"facebook_lead_id": "1", "facebook_form_id": None, "email": CUSTOMER}, False),
			({"facebook_lead_id": "1", "facebook_form_id": FORM, "email": None}, False),
			({"source": "META ADS", "email": CUSTOMER}, False),
		)
		for values, queued in cases:
			with self.subTest(values), patch("frappe.enqueue") as enqueue:
				lead = frappe.get_doc({"doctype": "CRM Lead", "name": "SO-TEST", **values})
				meta_lead_email.on_lead_insert(lead)
				self.assertEqual(enqueue.called, queued)

	def test_an_imported_lead_is_not_queued(self):
		lead = frappe.get_doc(
			{
				"doctype": "CRM Lead",
				"name": "SO-TEST",
				"facebook_lead_id": "1",
				"facebook_form_id": FORM,
				"email": CUSTOMER,
			}
		)
		with patch.dict(frappe.flags, in_import=True), patch("frappe.enqueue") as enqueue:
			meta_lead_email.on_lead_insert(lead)
		self.assertFalse(enqueue.called)

	def test_a_form_that_crm_does_not_sync_gets_no_email(self):
		lead = self.make_lead(facebook_form_id="so-test-other-form")
		meta_lead_email.send(lead.name)
		self.assertFalse(self.queued(lead.name))

	def test_the_lead_gets_the_email_with_its_links_and_pictures(self):
		lead = self.make_lead(first_name="Asha <b>", last_name="Rao")
		meta_lead_email.send(lead.name)

		(mail,) = self.queued(lead.name)
		self.assertIn(SENDER, mail.sender)
		self.assertIn("Flextra | Pranera", mail.sender)
		parts = self.parts(mail.message)
		html, text = parts["text/html"], parts["text/plain"]
		self.assertIn("Asha &lt;b&gt;", html)
		for link in LINKS.values():
			self.assertIn(link.replace("&", "&amp;"), html)
			self.assertIn(link, text)
		# every picture is inside the mail
		self.assertEqual(len(re.findall(r'src="cid:', html)), 6)
		self.assertNotIn("embed=", html)
		self.assertNotIn("hero-fabric-swirl", html)

	def parts(self, message: str) -> dict:
		mail = message_from_string(message, policy=policy.default)
		return {
			part.get_content_type(): part.get_content()
			for part in mail.walk()
			if part.get_content_maintype() == "text"
		}

	def test_every_picture_of_the_template_is_in_the_app(self):
		html = get_email_from_template(meta_lead_email.TEMPLATE, {})[0]
		pictures = re.findall(r'src="/assets/sales_one/([^"]+)"', html)
		self.assertEqual(len(pictures), 6)
		for picture in pictures:
			self.assertTrue(Path(frappe.get_app_path("sales_one", "public", picture)).exists(), picture)

	def test_the_sender_and_subject_follow_the_settings(self):
		self.settings.update(
			{
				"meta_email_account": self.other,
				"meta_email_sender_name": "Flextra",
				"meta_email_subject": "Hi",
			}
		)
		self.save()
		lead = self.make_lead()
		meta_lead_email.send(lead.name)

		(mail,) = self.queued(lead.name)
		self.assertIn(OTHER_SENDER, mail.sender)
		self.assertIn("Subject: Hi", mail.message)

	def test_a_copy_stays_on_the_lead_and_the_lead_is_still_new(self):
		lead = self.make_lead()
		meta_lead_email.send(lead.name)

		copy = frappe.get_last_doc("Communication", {"reference_name": lead.name})
		self.assertEqual(copy.communication_type, meta_lead_email.AUTOMATED)
		self.assertEqual(copy.recipients, CUSTOMER)
		(mail,) = self.queued(lead.name)
		self.assertEqual(mail.communication, copy.name)
		self.assertEqual(mail.message_id, copy.message_id)
		self.assertNotIn(lead.name, activity.last_activity("CRM Lead", [lead.name]))

		# a salesperson's own email is an action
		frappe.get_doc(
			{
				"doctype": "Communication",
				"communication_type": "Communication",
				"communication_medium": "Email",
				"sent_or_received": "Sent",
				"subject": "Samples",
				"content": "Hello",
				"reference_doctype": "CRM Lead",
				"reference_name": lead.name,
			}
		).insert(ignore_permissions=True)
		self.assertIn(lead.name, activity.last_activity("CRM Lead", [lead.name]))

	def test_nothing_is_sent_while_it_is_off(self):
		self.settings.meta_email_enabled = 0
		self.save()
		lead = self.make_lead()
		meta_lead_email.send(lead.name)
		self.assertFalse(self.queued(lead.name))
		self.assertFalse(frappe.db.exists("Communication", {"reference_name": lead.name}))

	def test_a_sender_that_can_no_longer_send_stops_the_email(self):
		# Frappe would send from the default account instead
		frappe.db.set_value("Email Account", self.account, "enable_outgoing", 0)
		lead = self.make_lead()
		self.assertRaises(frappe.ValidationError, meta_lead_email.send, lead.name)
		self.assertFalse(self.queued(lead.name))

	def test_it_turns_on_only_with_a_sender_and_working_links(self):
		cases = (
			("meta_email_account", None),
			("meta_email_catalogue_url", None),
			("meta_email_brand_video_url", None),
			("meta_email_sales_kit_video_url", "/private/files/kit.mp4"),
			("meta_email_sales_kit_video_url", "javascript:alert(1)"),
		)
		for field, value in cases:
			with self.subTest(field=field, value=value):
				settings = frappe.get_single("Sales One Settings")
				settings.set(field, value)
				self.assertRaises(frappe.ValidationError, meta_lead_email.validate_settings, settings)
		self.settings.update({"meta_email_enabled": 0, "meta_email_account": None})
		self.settings.update(dict.fromkeys(LINKS))
		meta_lead_email.validate_settings(self.settings)
