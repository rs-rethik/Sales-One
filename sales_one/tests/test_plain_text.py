import unittest

from sales_one import mail, suggest
from sales_one.plain_text import without_unseen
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
	def test_styles_cut_off_by_a_length_limit_are_left_out(self):
		self.assertEqual(without_unseen("<p>Hello</p><style>.px { padding"), "<p>Hello</p> ")
		self.assertEqual(without_unseen(None), "")

	def test_activity(self):
		row = {"creation": "2026-12-29 10:00:00"}
		self.assertNotIn("@media", _item("note", "Note", NEWSLETTER, row)["text"])
		self.assertEqual(_item("note", "Note", "<p>One</p><p>Two</p>", row)["text"], "One\nTwo")
		self.assertEqual(_item("note", "Note", "One\n\nTwo", row)["text"], "One\n\nTwo")
		self.assertEqual(_item("created", "Created", None, row)["text"], "")
		self.assertEqual(len(_item("note", "Note", "a" * 900, row)["text"]), TEXT_LIMIT + 1)

	def test_inbox_line_and_suggestions(self):
		self.assertNotIn("@media", mail.preview({"content": NEWSLETTER}))
		self.assertIn("Dear Ramesh", mail.preview({"content": NEWSLETTER}))
		self.assertNotIn("@media", suggest._mail_text({"content": NEWSLETTER}))
