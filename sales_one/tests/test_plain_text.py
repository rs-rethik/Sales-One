import unittest

from sales_one import mail, suggest
from sales_one.plain_text import email_lines
from sales_one.record import TEXT_LIMIT, _item

NEWSLETTER = """<style>
	@media only screen and (max-width:480px) {
		.outer { padding:0 !important; }
	}
</style>
<!-- [if mso]> <b>Outlook only</b> <![endif] -->
<div>&zwnj;&nbsp;&zwnj;</div>
<table><tbody><tr>
	<td>Garment
		samples</td>
	<td>Fibre &amp; yarn</td>
</tr><tr><td><h2>Thank you</h2><p>Dear Ramesh,</p></td></tr></tbody></table>"""


class TestPlainText(unittest.TestCase):
	def test_an_email_reads_without_its_styles(self):
		self.assertEqual(
			email_lines(NEWSLETTER), "Garment samples Fibre & yarn\nThank you\nDear Ramesh,"
		)

	def test_styles_cut_off_by_a_length_limit_are_left_out(self):
		self.assertEqual(email_lines("<p>Hello</p><style>.px { padding"), "Hello")

	def test_an_email_in_plain_text_keeps_its_lines(self):
		self.assertEqual(email_lines("Hello,\n\nPlease send 150 kg.\n"), "Hello,\nPlease send 150 kg.")
		self.assertEqual(email_lines(None), "")

	def test_activity(self):
		row = {"creation": "2026-12-29 10:00:00"}
		self.assertTrue(_item("email", "Hi", NEWSLETTER, row)["text"].startswith("Garment samples"))
		self.assertEqual(_item("note", "Note", "<p>One</p><p>Two</p>", row)["text"], "One\nTwo")
		self.assertEqual(_item("note", "Note", "One\n\nTwo", row)["text"], "One\n\nTwo")
		self.assertEqual(_item("created", "Created", None, row)["text"], "")
		self.assertEqual(len(_item("email", "Hi", "a" * 900, row)["text"]), TEXT_LIMIT + 1)

	def test_inbox_line_and_suggestions(self):
		self.assertNotIn("@media", mail.preview({"content": NEWSLETTER}))
		self.assertIn("Dear Ramesh", mail.preview({"content": NEWSLETTER}))
		self.assertNotIn("@media", suggest._mail_text({"content": NEWSLETTER}))
