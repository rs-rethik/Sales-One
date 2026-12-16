"""The stock card of Ask AI on the Stock page: what is available of a fabric and colour against the
quantity asked. Jarvis reads the question (sales_one/stock_jarvis.py); every number here is read from
ERPNext by sales_one/stock_board.py, so it is the one the Stock page shows.
"""

import frappe
from frappe import _
from frappe.utils import flt

from sales_one import stock, stock_board

MAX_ALTERNATIVES = 5
PIECE_UNITS = ("pcs", "pc", "nos", "no", "piece", "pieces")


def alternatives(fabric: str, colour: str, uom: str) -> dict:
	"""Other colours of the fabric with stock to sell, the most ordered first."""
	rows = []
	if stock_board.has_fabrics():
		items = stock_board.read_items({"commercial_name": fabric, "stock_uom": uom})
		for card in stock_board.fabric_cards(items, {}, every_row=True):
			rows += [row for row in card["rows"] if row["available"] > 0 and row["colour"] != colour]
	return {"fabric": fabric, "uom": uom, "rows": rows[:MAX_ALTERNATIVES]}


def clean(request: dict) -> dict:
	"""What was asked, as Jarvis names it, cut down to the keys and types a card is drawn from."""
	unit = str(request.get("unit") or "").strip().lower()
	return {
		"fabric": str(request.get("fabric") or "").strip()[:60],
		"colour": str(request.get("colour") or "").strip()[:60],
		"dia": str(request.get("dia") or "").strip()[:20],
		"quantity": max(flt(request.get("quantity")), 0),
		"unit": unit if unit in ("kg", "pcs") else "",
	}


def card(request: dict) -> dict:
	"""The stock of the fabric and colour asked for, and whether it covers the quantity."""
	words = stock.search_words(" ".join([request["fabric"], request["colour"], request["dia"]]))
	names = list(stock.items_matching(words)) if words else []
	best = _best_card(stock_board.fabric_cards(stock_board.read_items({"name": ["in", names]}), {}), request)
	if not best:
		said = " ".join(part for part in (request["fabric"], request["colour"], request["dia"]) if part)
		return {"found": False, "request": request, "message": _("No stock item matches “{0}”.").format(said)}
	row = _best_row(best["rows"], request["colour"])
	detail = stock_board.colour_stock(best["fabric"], row["colour"], best["uom"])
	# a dia in the question narrows the answer to it
	dias = [dia for dia in detail["dias"] if dia["name"] in names]
	available = flt(sum(dia["available"] for dia in dias), stock.QTY_PRECISION)
	return {
		"found": True,
		"request": request,
		"fabric": best["fabric"],
		"colour": row["colour"],
		"hex": row["hex"],
		"uom": best["uom"],
		"available": available,
		"in_stock": flt(sum(dia["in_stock"] for dia in dias), stock.QTY_PRECISION),
		"asked": request["quantity"],
		"verdict": _verdict(available, request["quantity"], row["status"]),
		"short_by": max(flt(request["quantity"] - available, stock.QTY_PRECISION), 0),
		"dias": dias,
	}


def _best_card(cards: list[dict], request: dict) -> dict | None:
	"""The card of the fabric asked for: the one with that very name, else the most ordered in the
	asked unit. With no unit a fabric (sold by weight) comes before its collars and cuffs (sold in
	pieces), which share its name."""
	wants_pieces = request["unit"] == "pcs"
	in_unit = [card for card in cards if _in_pieces(card["uom"]) == wants_pieces] or cards
	named = [card for card in in_unit if _same(card["fabric"], request["fabric"])]
	return next(iter(named or in_unit), None)


def _best_row(rows: list[dict], colour: str) -> dict:
	"""The colour asked for: "TRUE NAVY" itself before "DU TRUE NAVY", which holds the same words."""
	return next((row for row in rows if _same(row["colour"], colour)), rows[0])


def _same(one: str | None, other: str | None) -> bool:
	return (one or "").strip().casefold() == (other or "").strip().casefold()


def _in_pieces(uom: str) -> bool:
	return (uom or "").strip().lower() in PIECE_UNITS


def _verdict(available: float, asked: float, status: str) -> str:
	if available <= 0:
		return "Out of stock"
	if not asked:
		return "In stock" if status == "Available" else "Low stock"
	return "Can supply" if available >= asked else "Short"
