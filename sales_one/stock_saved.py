"""What the Stock page keeps for its users: the colours each one starred (favourites), and a log of
the searches and of the colour rows opened, which ranks the Frequently searched list.

The numbers on every row are sales_one/stock_board.py's, read with the user's own Item permissions.
"""

import hashlib

import frappe
from frappe import _
from frappe.query_builder import Order
from frappe.query_builder.functions import Count
from frappe.utils import add_days, cint, nowdate
from frappe.utils.caching import redis_cache

from sales_one import stock_board

FAVOURITE = "Sales One Stock Favourite"
SEARCH = "Sales One Stock Search"
MAX_FAVOURITES = 12
FREQUENT_ROWS = 6
FREQUENT_DAYS = 30
FREQUENT_TTL = 600
LOGS_A_MINUTE = 30
MAX_TEXT = 140


def lists(user: str) -> dict:
	"""The user's favourites and the rows every user opens most, with today's numbers."""
	starred = favourites(user)
	frequent = [tuple(pair) for pair in _frequent_pairs()]
	rows = stock_board.rows_of([*starred, *frequent])
	return {
		"favourites": [rows[pair] for pair in starred if pair in rows],
		"frequent": [rows[pair] for pair in frequent if pair in rows],
		# every starred pair, also one whose items are gone: the star can still be taken off
		"starred": [list(pair) for pair in starred],
	}


def favourites(user: str) -> list[tuple[str, str]]:
	rows = frappe.get_all(
		FAVOURITE,
		filters={"user": user},
		fields=["fabric", "colour"],
		order_by="creation desc",
		limit_page_length=MAX_FAVOURITES,
	)
	return [(row.fabric, row.colour or "") for row in rows]


def set_favourite(user: str, fabric: str, colour: str, starred: bool) -> list[list[str]]:
	"""Star a fabric and colour for the user, or take the star off. Returns the starred pairs."""
	fabric, colour = _name(fabric), _name(colour)
	if not fabric:
		frappe.throw(_("Pick a fabric to add to Favourites."))
	key = _pair_key(user, fabric, colour)
	if not starred:
		# the user's own row: the key holds the user, and neither part can be empty here
		frappe.db.delete(FAVOURITE, {"user": user, "pair_key": key})
	elif not frappe.db.exists(FAVOURITE, {"pair_key": key}):
		if frappe.db.count(FAVOURITE, {"user": user}) >= MAX_FAVOURITES:
			frappe.throw(
				_("You can keep {0} favourites. Take one off, then add this one.").format(MAX_FAVOURITES)
			)
		_insert_favourite(user, fabric, colour, key)
	return [list(pair) for pair in favourites(user)]


def log_search(user: str, text: str | None, fabric: str | None, colour: str | None, found: int | None):
	"""One line in the search log: a search and what it found, or the colour row opened from it."""
	text, fabric = _name(text)[:MAX_TEXT], _name(fabric)
	if not (text or fabric):
		return
	frappe.get_doc(
		{
			"doctype": SEARCH,
			"user": user,
			"searched_on": nowdate(),
			"search_text": text,
			"fabric": fabric,
			"colour": _name(colour) if fabric else "",
			"found": cint(found) if not fabric else 0,
		}
		# the app's own log of what the user did: users have no role on it
	).insert(ignore_permissions=True)


def _insert_favourite(user: str, fabric: str, colour: str, key: str):
	doc = frappe.get_doc(
		{"doctype": FAVOURITE, "user": user, "fabric": fabric, "colour": colour, "pair_key": key}
	)
	try:
		# the app's own record of the user's star: users have no role on it
		doc.insert(ignore_permissions=True)
	except frappe.UniqueValidationError:
		# two taps at once: the pair is starred, which is what was asked
		pass


@redis_cache(ttl=FREQUENT_TTL)
def _frequent_pairs() -> list[list[str]]:
	"""The (fabric, colour) rows opened most in the last days, by every user: names only, so they are
	read once for all. Each user then sees the numbers of the rows they may read."""
	log = frappe.qb.DocType(SEARCH)
	opened = Count(log.name)
	rows = (
		frappe.qb.from_(log)
		.select(log.fabric, log.colour, opened)
		.where(
			(log.searched_on >= add_days(nowdate(), -FREQUENT_DAYS))
			& log.fabric.isnotnull()
			& (log.fabric != "")
		)
		.groupby(log.fabric, log.colour)
		.orderby(opened, order=Order.desc)
		.orderby(log.fabric)
		.orderby(log.colour)
		.limit(FREQUENT_ROWS)
		.run()
	)
	return [[fabric, colour or ""] for fabric, colour, _opened in rows]


def _pair_key(user: str, fabric: str, colour: str) -> str:
	return hashlib.sha256(f"{user}\n{fabric.upper()}\n{colour.upper()}".encode()).hexdigest()


def _name(value: str | None) -> str:
	return str(value or "").strip()[:MAX_TEXT]
