"""Stock API for the Sales One app. The work is in sales_one/stock.py."""

import frappe
from frappe.rate_limiter import rate_limit

from sales_one import (
	access,
	stock,
	stock_alerts,
	stock_ask,
	stock_board,
	stock_jarvis,
	stock_requests,
	stock_saved,
	stock_share,
)


@frappe.whitelist(methods=["GET"])
def search_items(text: str, start: int = 0) -> dict:
	_require_stock_access()
	return stock.search(text, max(int(start), 0))


@frappe.whitelist(methods=["GET"])
def get_stock_board(text: str | None = None, start: int = 0) -> dict:
	"""The Stock page: the items the text finds, as one card per fabric with its colour rows."""
	_require_stock_access()
	return stock_board.board(text, max(int(start), 0))


@frappe.whitelist(methods=["GET"])
def get_stock_chips() -> dict:
	"""The Stock page's quick chips: the most ordered fabrics and colours."""
	_require_stock_access()
	return stock_board.chips()


@frappe.whitelist(methods=["GET"])
def get_recent_stock(pairs: str) -> list[dict]:
	"""Today's numbers for the colour rows the user opened last (a JSON list of [fabric, colour])."""
	_require_stock_access()
	return stock_board.recent(stock_board.parse_pairs(pairs))


@frappe.whitelist(methods=["GET"])
def get_saved_stock() -> dict:
	"""The Stock page's lists under the chips: the user's favourites and the rows opened most."""
	_require_stock_access()
	return stock_saved.lists(frappe.session.user)


@frappe.whitelist(methods=["POST"])
def set_stock_favourite(fabric: str, colour: str, starred: bool) -> list[list[str]]:
	"""Star a fabric and colour for the user (or take the star off). Returns their starred pairs."""
	_require_stock_access()
	return stock_saved.set_favourite(frappe.session.user, fabric, colour, bool(starred))


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=stock_saved.LOGS_A_MINUTE, seconds=60)
def log_stock_search(
	text: str | None = None, fabric: str | None = None, colour: str | None = None, found: int = 0
) -> None:
	"""Note a search of the Stock page, or the colour row opened from it, in the search log."""
	_require_stock_access()
	stock_saved.log_search(frappe.session.user, text, fabric, colour, found)


@frappe.whitelist(methods=["GET"])
def get_stock_list(pairs: str) -> list[dict]:
	"""Today's numbers for the lines ticked to share (a JSON list of [fabric, colour])."""
	_require_stock_access()
	return stock_share.rows(stock_board.parse_pairs(pairs, stock_share.MAX_LINES))


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=stock_share.SHARES_A_MINUTE, seconds=60)
def log_stock_share(pairs: str, channel: str, share_format: str, customer: str | None = None) -> str:
	"""Note a stock list the user sent to a customer: the lines, the channel and the format."""
	_require_stock_access()
	lines = stock_board.parse_pairs(pairs, stock_share.MAX_LINES)
	return stock_share.log(frappe.session.user, lines, channel, share_format, customer)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=stock_requests.REQUESTS_A_MINUTE, seconds=60)
def log_stock_enquiry(
	fabric: str,
	colour: str,
	quantity: float,
	customer: str | None = None,
	needed_by: str | None = None,
	note: str | None = None,
) -> str:
	"""Note what a customer asked for on the Stock page: the fabric, colour and quantity."""
	_require_stock_access()
	line = {"fabric": fabric, "colour": colour, "quantity": quantity, "needed_by": needed_by, "note": note}
	return stock_requests.log_enquiry(frappe.session.user, line, customer)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=stock_requests.REQUESTS_A_MINUTE, seconds=60)
def request_stock_mto(
	fabric: str,
	colour: str,
	quantity: float,
	customer: str,
	needed_by: str | None = None,
	note: str | None = None,
) -> str:
	"""Raise a made-to-order request for a customer from the Stock page."""
	_require_stock_access()
	line = {"fabric": fabric, "colour": colour, "quantity": quantity, "needed_by": needed_by, "note": note}
	return stock_requests.request_mto(frappe.session.user, line, customer)


@frappe.whitelist(methods=["GET"])
def get_stock_requests() -> dict:
	"""The user's own made-to-order requests and enquiries."""
	_require_stock_access()
	return stock_requests.mine(frappe.session.user)


@frappe.whitelist(methods=["POST"])
def close_stock_enquiry(name: str, status: str, lost_reason: str | None = None) -> None:
	"""Close the user's own enquiry as Supplied, or as Lost with the reason."""
	_require_stock_access()
	stock_requests.close_enquiry(frappe.session.user, name, status, lost_reason)


@frappe.whitelist(methods=["GET"])
def get_stock_alert(fabric: str, colour: str | None = None) -> bool:
	"""Whether the user waits to be told when this out-of-stock colour is back."""
	_require_stock_access()
	return stock_alerts.is_watching(frappe.session.user, fabric, colour)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=stock_alerts.ALERTS_A_MINUTE, seconds=60)
def set_stock_alert(fabric: str, on: bool, colour: str | None = None) -> bool:
	"""Notify me when back in stock: start (on) or stop waiting on an out-of-stock colour."""
	_require_stock_access()
	return stock_alerts.set_alert(frappe.session.user, fabric, colour, bool(on))


@frappe.whitelist(methods=["GET"])
def get_colour_stock(fabric: str, colour: str, uom: str) -> dict:
	"""One colour row's items: each dia with its own stock."""
	_require_stock_access()
	return stock_board.colour_stock(fabric, colour, uom)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=stock_jarvis.PER_MINUTE, seconds=60)
def ask_stock(question: str, conversation: str | None = None) -> dict:
	"""Ask AI on the Stock page: send the question to Jarvis, in the Jarvis chat of the question
	before if there was one. Jarvis saves the question in the user's own chat."""
	_require_stock_access()
	return stock_jarvis.ask(question, conversation)


@frappe.whitelist(methods=["GET"])
def get_stock_answer(conversation: str, message: str) -> dict:
	"""Jarvis's reply to a question of Ask AI, and the stock card for the fabric it names."""
	_require_stock_access()
	return stock_jarvis.answer(conversation, message)


@frappe.whitelist(methods=["GET"])
def get_stock_alternatives(fabric: str, colour: str, uom: str) -> dict:
	"""Other colours of the fabric that have stock to sell."""
	_require_stock_access()
	return stock_ask.alternatives(fabric, colour, uom)


@frappe.whitelist(methods=["GET"])
def get_catalogue(
	text: str | None = None, item_group: str | None = None, start: int = 0, sort: str = "stock"
) -> dict:
	"""The lead form's product catalogue: items to browse, by group or by search, in stock first."""
	_require_stock_access()
	return stock.catalogue(text, item_group, max(int(start), 0), sort)


@frappe.whitelist(methods=["GET"])
def get_item_groups(parent: str | None = None, text: str | None = None) -> dict:
	"""The catalogue's categories: one level of the Item Group tree, or the groups a search finds."""
	_require_stock_access()
	return stock.item_groups(parent, text)


@frappe.whitelist(methods=["GET"])
def get_item_stock(item_code: str) -> dict:
	_require_stock_access()
	return stock.item_stock(item_code)


@frappe.whitelist(methods=["GET"])
def get_batches(item_code: str, warehouse: str | None = None, first: str | None = None) -> dict:
	"""The item's batches in the warehouse, or in every warehouse when none is given; `first` leads."""
	_require_stock_access()
	if warehouse:
		frappe.has_permission("Warehouse", "read", doc=warehouse, throw=True)
	return stock.batches(item_code, warehouse, first)


def _require_stock_access():
	"""Items and stock levels: ERPNext gives both to Sales User and Sales Manager."""
	access.require_user()
	for doctype in ("Item", "Bin"):
		frappe.has_permission(doctype, "read", throw=True)
