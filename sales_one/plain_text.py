"""HTML (an email, a note, a comment) as the plain text people read."""

import html
import re

from frappe.utils import strip_html

# what a mail program never shows: its styles and scripts, the page's head, comments. One cut off by a
# length limit has no end tag.
UNSEEN = re.compile(r"<(style|script|head|title)\b.*?(</\1\s*>|\Z)|<!--.*?(-->|\Z)", re.I | re.S)
LINE_END = re.compile(r"<br\s*/?>|</(p|div|li|tr|table|h\d)\s*>", re.I)
CELL_END = re.compile(r"</t[dh]\s*>", re.I)
TAG = re.compile(r"</?[a-z][^>]*>", re.I)
# spaces, and the invisible characters newsletters pad their first line with
BLANK = re.compile(r"[\s\u00ad\u034f\u200b-\u200f\u2060\ufeff]*")


def without_unseen(text: str | None) -> str:
	"""The HTML without its styles, scripts and comments: strip_html removes only the tags, and would
	leave their code as text."""
	return UNSEEN.sub(" ", text or "")


def email_lines(text: str | None) -> str:
	"""An email's text, a line for each paragraph, heading and table row."""
	text = without_unseen(text)
	if TAG.search(text):
		# the line breaks of the HTML source aren't the mail's own
		text = CELL_END.sub(" ", LINE_END.sub("\n", re.sub(r"\s+", " ", text)))
	text = html.unescape(strip_html(text))
	lines = (re.sub(r"[ \t\u00a0]+", " ", line).strip() for line in text.splitlines())
	return "\n".join(line for line in lines if not BLANK.fullmatch(line))
