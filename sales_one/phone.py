"""Mobile numbers: the country code and how many digits a mobile number has there.

The same rules as the form (frontend/src/utils/phone.js), checked again on save. A number without
"+" is an Indian one, as numbers were typed before the country code picker.
"""

import re

import frappe
from frappe import _

INDIA = "91"

# country code: (name, fewest digits, most digits) of the mobile number after the code
COUNTRIES = {
	"91": ("India", 10, 10),
	"971": ("United Arab Emirates", 9, 9),
	"966": ("Saudi Arabia", 9, 9),
	"974": ("Qatar", 8, 8),
	"968": ("Oman", 8, 8),
	"965": ("Kuwait", 8, 8),
	"973": ("Bahrain", 8, 8),
	"94": ("Sri Lanka", 9, 9),
	"880": ("Bangladesh", 10, 10),
	"977": ("Nepal", 10, 10),
	"65": ("Singapore", 8, 8),
	"60": ("Malaysia", 9, 10),
	"61": ("Australia", 9, 9),
	"49": ("Germany", 10, 11),
	"33": ("France", 9, 9),
	"39": ("Italy", 9, 10),
	"44": ("United Kingdom", 10, 10),
	"1": ("United States / Canada", 10, 10),
}
# longest first, so "971" isn't read as "97…"
CODES = sorted(COUNTRIES, key=len, reverse=True)


def check_mobile(value: str | None) -> str:
	"""The number as typed (trimmed), when it is a valid mobile number; else stop with why."""
	text = (value or "").strip()
	if re.search(r"[^\d\s+()-]", text):
		frappe.throw(_("A mobile number has digits only."))
	digits = re.sub(r"\D", "", text)
	code, number = _split(text, digits)
	country, fewest, most = COUNTRIES[code]
	if code == INDIA and not (len(number) == 10 and number[0] in "6789"):
		frappe.throw(_("Type the 10-digit mobile number. An Indian mobile starts with 6, 7, 8 or 9."))
	if not fewest <= len(number) <= most:
		count = str(fewest) if fewest == most else f"{fewest} to {most}"
		frappe.throw(
			_("A mobile number in {0} has {1} digits. {2} has {3}.").format(country, count, text, len(number))
		)
	return text


def _split(text: str, digits: str) -> tuple[str, str]:
	if not text.startswith("+"):
		return INDIA, digits
	code = next((c for c in CODES if digits.startswith(c)), None)
	if not code:
		frappe.throw(_("Pick the country code from the list: {0} isn't one Sales One knows.").format(text))
	return code, digits[len(code) :]
