import io
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from PIL import Image

from sales_one import record, record_email, record_files, scope
from sales_one.activity import DEAL, LEAD
from sales_one.api import pipeline as api
from sales_one.tests.test_today import make_deal
from sales_one.tests.utils import make_user

REP = "so.files.rep@example.com"
OTHER = "so.files.other@example.com"


def picture(side: int = 900) -> bytes:
	out = io.BytesIO()
	Image.new("RGB", (side, side), "green").save(out, "JPEG")
	return out.getvalue()


def attach(doctype: str, name: str, file_name: str, content: bytes = b"text") -> str:
	return (
		frappe.get_doc(
			{
				"doctype": "File",
				"file_name": file_name,
				"attached_to_doctype": doctype,
				"attached_to_name": name,
				"is_private": 1,
				"content": content,
			}
		)
		.insert(ignore_permissions=True)
		.name
	)


def mail_on(name: str, content: str = "<p>Spec attached</p>") -> str:
	return (
		frappe.get_doc(
			{
				"doctype": "Communication",
				"communication_type": "Communication",
				"communication_medium": "Email",
				"sent_or_received": "Received",
				"subject": "Spec",
				"content": content,
				"reference_doctype": DEAL,
				"reference_name": name,
			}
		)
		.insert(ignore_permissions=True)
		.name
	)


class TestRecordFiles(FrappeTestCase):
	def setUp(self):
		make_user(REP, "Sales One User", "Sales User")
		make_user(OTHER, "Sales One User", "Sales User")
		scope.clear()
		self.deal = make_deal(REP, "Files Garments Test")

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.local.response = frappe._dict(docs=[])
		frappe.db.rollback()

	def files(self) -> dict:
		return {f["file_name"]: f for f in record_files.of(DEAL, self.deal)["files"]}

	def test_files_on_the_record_and_its_emails(self):
		attach(DEAL, self.deal, "so-photo.jpg", picture())
		mail = mail_on(self.deal)
		attach("Communication", mail, "so-spec.txt")
		frappe.set_user(REP)
		files = self.files()
		self.assertEqual(set(files), {"so-photo.jpg", "so-spec.txt"})
		self.assertTrue(files["so-photo.jpg"]["thumb"])
		self.assertIsNone(files["so-spec.txt"]["thumb"])
		self.assertEqual(files["so-spec.txt"]["source"], "Email")
		shown = record.get(DEAL, self.deal)["timeline"]
		self.assertEqual(
			[f["file_name"] for i in shown if i["kind"] == "email" for f in i["files"]], ["so-spec.txt"]
		)
		# opened by the rep, though a sales user has no right on Communication itself
		api.open_file(DEAL, self.deal, files["so-spec.txt"]["name"])
		self.assertEqual(frappe.local.response.filecontent, b"text")

	def test_an_email_in_activity_and_opened(self):
		mail = mail_on(self.deal)
		logo = attach("Communication", mail, "so-logo.jpg", picture(40))
		attach("Communication", mail, "so-spec.txt")
		url = frappe.db.get_value("File", logo, "file_url")
		seen = "/api/method/frappe.core.doctype.communication.email.mark_email_as_seen?name=x"
		frappe.db.set_value(
			"Communication", mail, "content", f'<p>Hello</p><img src="{url}"><img src="{seen}" width="1">'
		)
		frappe.set_user(REP)
		line = next(i for i in record.get(DEAL, self.deal)["timeline"] if i["kind"] == "email")
		self.assertEqual((line["title"], line["text"], line["email"]), ("Spec", "", mail))
		self.assertEqual(line["status"]["text"], "Received")
		opened = api.get_email(DEAL, self.deal, mail)
		self.assertEqual([f["file_name"] for f in opened["files"]], ["so-spec.txt"])
		self.assertIn("api.pipeline.open_file", opened["content"])
		self.assertNotIn(url, opened["content"])
		self.assertNotIn("mark_email_as_seen", opened["content"])
		# neither someone without the deal, nor through another deal
		frappe.set_user(OTHER)
		self.assertRaises(frappe.PermissionError, api.get_email, DEAL, self.deal, mail)
		frappe.set_user("Administrator")
		other = make_deal(OTHER, "Files Elsewhere Test")
		self.assertRaises(frappe.PermissionError, api.get_email, DEAL, other, mail)

	def test_the_status_of_a_sent_email(self):
		mail = mail_on(self.deal)
		frappe.db.set_value("Communication", mail, "sent_or_received", "Sent")

		def badge(status, queued=None):
			frappe.db.set_value("Communication", mail, "delivery_status", status)
			with patch("sales_one.record_email._queued", return_value={mail: queued} if queued else {}):
				return record_email.lines([mail])[mail]["status"]["text"]

		self.assertEqual(badge("Read"), "Opened")
		self.assertEqual(badge("Error"), "Failed")
		self.assertEqual(badge("", "Not Sent"), "Waiting to send")
		self.assertEqual(badge("", "Sent"), "Sent")
		self.assertEqual(badge(""), "Status not known")

	def test_a_signature_logo_is_not_a_file(self):
		mail = mail_on(self.deal)
		logo = attach("Communication", mail, "so-logo.jpg", picture(40))
		url = frappe.db.get_value("File", logo, "file_url")
		frappe.db.set_value("Communication", mail, "content", f'<p>Regards</p><img src="{url}">')
		self.assertEqual(self.files(), {})

	def test_the_small_picture(self):
		file = attach(DEAL, self.deal, "so-big.jpg", picture())
		api.open_file(DEAL, self.deal, file, thumb=1)
		with Image.open(io.BytesIO(frappe.local.response.filecontent)) as image:
			self.assertEqual(max(image.size), record_files.THUMB_PIXELS)

	def test_a_page_is_downloaded_not_run(self):
		for name in ("so-page.html", "so-drawing.svg"):
			file = attach(DEAL, self.deal, name, b"<script>alert(1)</script>")
			api.open_file(DEAL, self.deal, file)
			self.assertEqual(frappe.local.response.display_content_as, "attachment", name)

	def test_who_may_open_and_add(self):
		file = attach(DEAL, self.deal, "so-price.txt")
		elsewhere = attach(DEAL, make_deal(OTHER, "Files Elsewhere Test"), "so-other.txt")
		frappe.set_user(REP)
		# a file of a record they can't open, asked for through one they can
		self.assertRaises(frappe.PermissionError, api.open_file, DEAL, self.deal, elsewhere)
		frappe.set_user(OTHER)
		self.assertRaises(frappe.PermissionError, api.open_file, DEAL, self.deal, file)
		frappe.local.uploaded_file, frappe.local.uploaded_filename = b"x", "so-x.txt"
		self.assertRaises(frappe.PermissionError, record_files.add, DEAL, self.deal)

	def test_the_rep_adds_a_file(self):
		frappe.set_user(REP)
		frappe.local.uploaded_file, frappe.local.uploaded_filename = b"150 kg navy", "so-order.txt"
		frappe.local.form_dict = frappe._dict(record_doctype=DEAL, record_name=self.deal)
		file = frappe.get_doc("File", api.add_file()["name"])
		self.assertEqual((file.is_private, file.attached_to_name), (1, self.deal))
		self.assertIn("so-order.txt", self.files())

	def test_a_deal_shows_its_leads_files(self):
		lead = frappe.get_doc({"doctype": LEAD, "first_name": "Files Lead Test", "lead_owner": REP})
		lead.insert(ignore_permissions=True)
		attach(LEAD, lead.name, "so-card.txt")
		frappe.db.set_value(DEAL, self.deal, "lead", lead.name)
		frappe.set_user(REP)
		self.assertEqual(self.files()["so-card.txt"]["source"], "Lead")

	def test_whatsapp_files_need_the_chat(self):
		if "periskope_connector" not in frappe.get_installed_apps():
			self.skipTest("needs Pranera Connect")
		row = frappe._dict(
			name="M1", message_type="image", media_filename=None, message_timestamp="2026-12-29 10:00:00"
		)
		get_all = frappe.get_all

		def chats(doctype, *args, **kwargs):
			return ["CHAT-1"] if doctype == "Periskope Chat" else get_all(doctype, *args, **kwargs)

		for allowed in (True, False):
			with (
				patch("sales_one.chat.has_inbox", return_value=True),
				patch("sales_one.chat.files", return_value=([row], 9)),
				patch("periskope_connector.access.can_see_chat", return_value=allowed),
				patch("sales_one.record_files.frappe.get_all", side_effect=chats),
			):
				found = record_files.of(DEAL, self.deal)
			self.assertEqual([f["file_name"] for f in found["files"]], ["Photo"] if allowed else [])
			self.assertEqual(found["more_in_chat"], 8 if allowed else 0)
