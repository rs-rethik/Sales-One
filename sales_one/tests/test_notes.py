"""Notes and voice notes (sales_one/notes.py): saving, filing, and who may read and hear them."""

from inspect import unwrap
from io import BytesIO
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from werkzeug.test import EnvironBuilder
from werkzeug.wrappers import Request

from sales_one import notes, record
from sales_one.api import notes as api
from sales_one.tests.test_scope import LEAD, NO_ROLE, NORTH_ONE, NORTH_TWO, SOUTH_ONE, make_hierarchy

WEBM = b"\x1aE\xdf\xa3" + b"so-test-voice" * 40
MP4 = b"\x00\x00\x00\x20ftypiso5" + b"so-test-voice" * 40


def make_customer(name: str) -> str:
	# inserted as is: ERPNext's and the site's own customer checks aren't what is tested here
	frappe.get_doc({"doctype": "Customer", "name": name, "customer_name": name}).db_insert()
	return name


class TestNotes(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()  # it rolls back what is made here when the class is done
		make_hierarchy()
		cls.lead = frappe.get_doc(
			{
				"doctype": LEAD,
				"first_name": "Ravi",
				"organization": "SO Notes Mills",
				"lead_owner": NORTH_ONE,
				"territory": "SO North City",
			}
		).insert(ignore_permissions=True)
		cls.customer = make_customer("SO Notes Customer")

	def setUp(self):
		frappe.db.savepoint("notes_test")
		frappe.set_user(NORTH_ONE)

	def tearDown(self):
		frappe.set_user("Administrator")
		for file in frappe.get_all(
			"File", filters={"attached_to_doctype": notes.NOTE, "file_name": ["like", "voice-note-%"]}
		):
			doc = frappe.get_doc("File", file.name)
			with open(doc.get_full_path(), "rb") as stored:
				made_here = b"so-test-voice" in stored.read()
			if made_here:
				doc.delete(ignore_permissions=True)  # its file on the disk too
		frappe.db.rollback(save_point="notes_test")

	def hear(self, note: str, user: str, **headers):
		frappe.set_user(user)
		request = Request(EnvironBuilder(headers=headers).get_environ())
		with patch.object(frappe.local, "request", request, create=True):
			return api.voice(note)

	def test_a_typed_note_shows_on_its_lead(self):
		saved = api.save_note("Wants 40s <b>combed</b>\nCall on Monday", LEAD, self.lead.name)
		doc = frappe.get_doc(notes.NOTE, saved["name"])
		self.assertEqual(doc.owner, NORTH_ONE)
		self.assertNotIn("<b>", doc.content)
		row = next(i for i in record.timeline(LEAD, self.lead.name) if i.get("note") == saved["name"])
		self.assertEqual(row["text"], "Wants 40s <b>combed</b>\nCall on Monday")
		self.assertEqual(row["title"], "")  # not said twice
		self.assertNotIn("voice", row)

	def test_a_long_note_is_shown_whole(self):
		text = "word " * 400
		saved = api.save_note(text, LEAD, self.lead.name)
		row = next(i for i in record.timeline(LEAD, self.lead.name) if i.get("note") == saved["name"])
		self.assertEqual(row["text"], text.strip())

	def test_a_recording_is_private_and_shows_its_length(self):
		saved = notes.save("", LEAD, self.lead.name, WEBM, 83)
		file = frappe.get_doc("File", {"attached_to_doctype": notes.NOTE, "attached_to_name": saved["name"]})
		self.assertTrue(file.is_private)
		row = next(i for i in record.timeline(LEAD, self.lead.name) if i.get("note") == saved["name"])
		self.assertEqual((row["title"], row["voice"]), ("Voice note", 83))

	def test_a_recording_comes_in_the_request(self):
		# without its rate limit, which needs a caller's address
		sent = EnvironBuilder(method="POST", data={"voice": (BytesIO(MP4), "voice-note.m4a")})
		request = Request(sent.get_environ())
		with patch.object(frappe.local, "request", request, create=True):
			saved = unwrap(api.save_note)("", LEAD, self.lead.name, "12")
		self.assertEqual(notes.voices([saved["name"]]), {saved["name"]: 12})

	def test_who_hears_a_leads_recording(self):
		note = notes.save("", LEAD, self.lead.name, WEBM, 5)["name"]
		for user in (NORTH_ONE, NORTH_TWO):  # the owner, and a colleague of the same region
			response = self.hear(note, user)
			response.direct_passthrough = False
			self.assertEqual(response.get_data(), WEBM)
			self.assertEqual(response.headers["Content-Type"], "audio/webm")
		for user in (SOUTH_ONE, NO_ROLE):
			with self.subTest(user), self.assertRaises(frappe.PermissionError):
				self.hear(note, user)

	def test_a_phone_can_seek_in_a_recording(self):
		note = notes.save("", LEAD, self.lead.name, MP4, 5)["name"]
		response = self.hear(note, NORTH_ONE, Range="bytes=4-7")
		response.direct_passthrough = False
		self.assertEqual((response.status_code, response.get_data()), (206, b"ftyp"))
		self.assertEqual(response.headers["Content-Type"], "audio/mp4")

	def test_a_note_for_nobody_is_only_its_writers(self):
		note = notes.save("", None, None, WEBM, 5)["name"]
		self.assertEqual([n["name"] for n in api.my_notes(unfiled=1)["rows"]], [note])
		with self.assertRaises(frappe.PermissionError):
			self.hear(note, NORTH_TWO)
		self.assertNotIn(note, [n["name"] for n in api.my_notes()["rows"]])

	def test_a_note_is_linked_later_by_its_writer(self):
		note = api.save_note("Met at the expo")["name"]
		frappe.set_user(NORTH_TWO)
		with self.assertRaises(frappe.PermissionError):
			api.file_note(note, LEAD, self.lead.name)
		frappe.set_user(NORTH_ONE)
		linked = api.file_note(note, "Customer", self.customer)
		self.assertEqual(linked["record"]["title"], self.customer)
		self.assertFalse(api.my_notes(unfiled=1)["rows"])
		self.assertEqual([n["name"] for n in notes.of_customer(self.customer)], [note])

	def test_a_customers_note_is_read_by_who_may_read_the_customer(self):
		note = notes.save("Pays late", "Customer", self.customer, WEBM, 5)["name"]
		self.assertEqual(self.hear(note, SOUTH_ONE).status_code, 200)
		with patch("sales_one.notes.frappe.has_permission", side_effect=lambda dt, *a, **k: dt != "Customer"):
			with self.assertRaises(frappe.PermissionError):
				self.hear(note, SOUTH_ONE)

	def test_a_note_goes_only_where_the_user_reaches(self):
		frappe.set_user(SOUTH_ONE)
		with self.assertRaises(frappe.PermissionError):
			api.save_note("Not mine", LEAD, self.lead.name)
		for doctype, name in (("User", "Administrator"), (LEAD, None), (None, self.lead.name)):
			with self.subTest(doctype), self.assertRaises(frappe.ValidationError):
				api.save_note("Elsewhere", doctype, name)

	def test_what_is_not_a_note_is_refused(self):
		for text, voice in (("  ", None), ("", b"<html>so-test-voice"), ("x" * 5001, None)):
			with self.subTest(text[:5]), self.assertRaises(frappe.ValidationError):
				notes.save(text, None, None, voice)
		with patch.object(notes, "MAX_BYTES", 10), self.assertRaises(frappe.ValidationError):
			notes.save("", None, None, WEBM)

	def test_other_files_on_a_note_are_not_played(self):
		note = api.save_note("With a file")["name"]
		frappe.get_doc(
			{
				"doctype": "File",
				"file_name": "price.txt",
				"content": "so-test-voice",
				"is_private": 1,
				"attached_to_doctype": notes.NOTE,
				"attached_to_name": note,
			}
		).insert(ignore_permissions=True)
		with self.assertRaises(frappe.PermissionError):
			self.hear(note, NORTH_ONE)

	def test_no_role_no_notes(self):
		frappe.set_user(NO_ROLE)
		for call in (api.my_notes, lambda: api.save_note("Hello")):
			with self.assertRaises(frappe.PermissionError):
				call()
