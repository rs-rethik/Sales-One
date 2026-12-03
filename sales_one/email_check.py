"""Email addresses on leads and deals: a real address, not junk typed to get past the field.

The same rules as the form (frontend/src/utils/email.js), checked again on save:
- the shape: name@domain.tld, no spaces, no two dots in a row, a 2+ letter ending;
- no placeholder: test@test.com, na@na.com, 9898989898@noemail.local, anything @example.com;
- no throwaway inbox (mailinator, yopmail, ...);
- no misspelt big provider: gmial.com, gmail.co, yaho.com ("did you mean gmail.com?").
"""

import re

import frappe
from frappe import _

SHAPE = re.compile(
	r"^[a-z0-9](?:[a-z0-9._%+'-]*[a-z0-9_-])?@[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)*\.[a-z]{2,}$"
)
# what people type when they have no address
JUNK_NAMES = {
	"na",
	"nil",
	"none",
	"null",
	"no",
	"noemail",
	"nomail",
	"noreply",
	"test",
	"abc",
	"xyz",
	"asdf",
	"qwerty",
	"dummy",
	"sample",
}
JUNK_DOMAINS = {
	"example.com",
	"example.org",
	"example.net",
	"test.com",
	"abc.com",
	"xyz.com",
	"asdf.com",
	"na.com",
	"nil.com",
	"none.com",
	"noemail.com",
	"nomail.com",
	"domain.com",
}
# endings that never take mail
JUNK_ENDINGS = (".local", ".localhost", ".test", ".invalid", ".example", ".lan")
THROWAWAY = {
	"mailinator.com",
	"yopmail.com",
	"guerrillamail.com",
	"10minutemail.com",
	"tempmail.com",
	"temp-mail.org",
	"trashmail.com",
	"sharklasers.com",
	"getnada.com",
	"dispostable.com",
	"maildrop.cc",
}
# common slips in the big providers' names
MISSPELT = {
	"gmail.com": (
		"gmial.com",
		"gmal.com",
		"gamil.com",
		"gnail.com",
		"gmaill.com",
		"gmail.co",
		"gmail.cm",
		"gmail.con",
		"gmai.com",
		"gmail.in",
	),
	"yahoo.com": ("yaho.com", "yahooo.com", "yahoo.co", "yahoo.con", "yhoo.com"),
	"hotmail.com": ("hotmal.com", "hotmial.com", "hotmail.co", "hotmail.con"),
	"outlook.com": ("outlok.com", "outlook.co", "outlook.con"),
	"rediffmail.com": ("redifmail.com", "rediffmail.co", "rediffmial.com"),
}
TYPO_OF = {typo: right for right, typos in MISSPELT.items() for typo in typos}


def check_email(value: str | None) -> str:
	"""The address trimmed and in small letters, "" when none was typed; junk stops the save."""
	email = (value or "").strip().lower()
	if not email:
		return ""
	problem = email_problem(email)
	if problem:
		frappe.throw(problem, frappe.InvalidEmailAddressError)
	return email


def email_problem(email: str) -> str:
	"""Why the address can't be used, or "" when it can. ``email`` is trimmed and in small letters."""
	if len(email) > 254 or not SHAPE.match(email) or ".." in email:
		return _("{0} isn't an email address. Type it as name@company.com.").format(email)
	name, domain = email.rsplit("@", 1)
	if len(name) > 64:
		return _("{0} isn't an email address: the part before @ is too long.").format(email)
	if domain in TYPO_OF:
		return _("{0} looks misspelt. Did you mean {1}?").format(email, f"{name}@{TYPO_OF[domain]}")
	if domain in THROWAWAY:
		return _("{0} is a throwaway inbox. Ask for their own email address.").format(email)
	placeholder = (
		domain in JUNK_DOMAINS
		or domain.endswith(JUNK_ENDINGS)
		or name in JUNK_NAMES
		or len(set(name.replace(".", ""))) == 1
	)
	if placeholder:
		return _("{0} isn't a real email address. Leave it empty if they have none.").format(email)
	return ""
