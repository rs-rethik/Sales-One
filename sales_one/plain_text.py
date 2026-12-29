"""HTML (an email, a note, a comment) as the plain text people read."""

import re

# what a mail program never shows: its styles and scripts, the page's head, comments. One cut off by a
# length limit has no end tag.
UNSEEN = re.compile(r"<(style|script|head|title)\b.*?(</\1\s*>|\Z)|<!--.*?(-->|\Z)", re.I | re.S)


def without_unseen(text: str | None) -> str:
	"""The HTML without its styles, scripts and comments: strip_html removes only the tags, and would
	leave their code as text."""
	return UNSEEN.sub(" ", text or "")
