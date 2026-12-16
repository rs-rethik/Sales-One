"""Stock API for the Sales One app. The work is in sales_one/stock.py."""

import frappe
from frappe.rate_limiter import rate_limit

from sales_one import access, stock, stock_ask, stock_board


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
def get_colour_stock(fabric: str, colour: str, uom: str) -> dict:
	"""One colour row's items: each dia with its own stock."""
	_require_stock_access()
	return stock_board.colour_stock(fabric, colour, uom)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=stock_ask.PER_MINUTE, seconds=60)
def ask_stock(question: str, previous: str | None = None) -> dict:
	"""Ask AI on the Stock page: the stock of the fabric and colour the question is about. `previous`
	is the request of the question before, as JSON, so "what about rama blue?" keeps the fabric.
	Nothing is saved."""
	_require_stock_access()
	return stock_ask.ask(question, stock_ask.parse_previous(previous))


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
