"""Ask AI on the Stock page: "Mars navy 500 kg?" answered with the stock of that fabric and colour.

The AI only reads the question into a fabric, a colour, a dia and a quantity (sales_one/ai.py, Sales
One's own key). Every number in the answer is read from ERPNext by sales_one/stock_board.py, so the AI
can't make up stock.
"""

import frappe
from frappe import _
from frappe.utils import flt

from sales_one import ai, stock, stock_board

PER_MINUTE = 10
MAX_QUESTION = 300
MAX_ALTERNATIVES = 5
PIECE_UNITS = ("pcs", "pc", "nos", "no", "piece", "pieces")
# what the AI fills in; the keys of a previous request the page sends back are the same
REQUEST = {
	"type": "object",
	"properties": {
		"about_stock": {"type": "boolean"},
		"fabric": {"type": "string"},
		"colour": {"type": "string"},
		"dia": {"type": "string"},
		"quantity": {"type": "number"},
		"unit": {"type": "string", "enum": ["kg", "pcs", ""]},
	},
	"required": ["about_stock", "fabric", "colour", "dia", "quantity", "unit"],
	"additionalProperties": False,
}
SYSTEM = (
	"You read what a sales person of a knitted-fabric company asks about stock, typed or spoken, and "
	"fill in what they ask for.\n"
	"- fabric: the fabric's trade name with its number, as they said it, such as 'Mars 200' or 'Selina'. "
	"Empty when they name none.\n"
	"- colour: the colour as they said it, such as 'navy' or 'rama blue'. Empty when they name none.\n"
	"- dia: the dia or width, such as '68' or '72OW'. Empty when they name none.\n"
	"- quantity: the quantity they need, as a number. 0 when they give none.\n"
	"- unit: 'kg' for a weight, 'pcs' for pieces, empty when they give no quantity.\n"
	"- about_stock: false when the message isn't about a fabric's stock.\n"
	"A message can follow an earlier one ('what about rama blue?', 'and 800 kg?'). The earlier request "
	"is then given first: keep its values for everything the new message doesn't change."
)


def ask(question: str, previous: dict | None = None) -> dict:
	"""The stock of the fabric and colour the question is about, and whether it covers the quantity."""
	question = stock.visible(question).strip()[:MAX_QUESTION]
	if not question:
		frappe.throw(_("Ask about a fabric or a colour."))
	request = _clean(ai.complete_json(SYSTEM, _message(question, previous), REQUEST, max_tokens=300))
	if not request["about_stock"] or not (request["fabric"] or request["colour"]):
		return {"found": False, "message": _("Ask about a fabric or a colour, such as “mars navy 500 kg”.")}
	return _answer(request)


def alternatives(fabric: str, colour: str, uom: str) -> dict:
	"""Other colours of the fabric with stock to sell, the most ordered first."""
	rows = []
	if stock_board.has_fabrics():
		items = stock_board.read_items({"commercial_name": fabric, "stock_uom": uom})
		for card in stock_board.fabric_cards(items, {}, every_row=True):
			rows += [row for row in card["rows"] if row["available"] > 0 and row["colour"] != colour]
	return {"fabric": fabric, "uom": uom, "rows": rows[:MAX_ALTERNATIVES]}


def parse_previous(previous: str | None) -> dict | None:
	"""The earlier request as the page sends it back: only the keys and types the AI may fill in."""
	if not previous:
		return None
	parsed = frappe.parse_json(previous)
	if not isinstance(parsed, dict):
		frappe.throw(_("The earlier question must be an object."))
	return _clean(parsed)


def _clean(request: dict) -> dict:
	unit = str(request.get("unit") or "").strip().lower()
	return {
		"about_stock": bool(request.get("about_stock", True)),
		"fabric": str(request.get("fabric") or "").strip()[:60],
		"colour": str(request.get("colour") or "").strip()[:60],
		"dia": str(request.get("dia") or "").strip()[:20],
		"quantity": max(flt(request.get("quantity")), 0),
		"unit": unit if unit in ("kg", "pcs") else "",
	}


def _message(question: str, previous: dict | None) -> str:
	if not previous:
		return question
	earlier = ", ".join(f"{key}: {previous[key]}" for key in ("fabric", "colour", "dia", "quantity", "unit"))
	return f"Earlier request: {earlier}\nNew message: {question}"


def _answer(request: dict) -> dict:
	words = stock.search_words(" ".join([request["fabric"], request["colour"], request["dia"]]))
	names = list(stock.items_matching(words)) if words else []
	card = _best_card(
		stock_board.fabric_cards(stock_board.read_items({"name": ["in", names]}), {}), request["unit"]
	)
	if not card:
		said = " ".join(part for part in (request["fabric"], request["colour"], request["dia"]) if part)
		return {"found": False, "request": request, "message": _("No stock item matches “{0}”.").format(said)}
	row = card["rows"][0]
	detail = stock_board.colour_stock(card["fabric"], row["colour"], card["uom"])
	# a dia in the question narrows the answer to it
	dias = [dia for dia in detail["dias"] if dia["name"] in names]
	available = flt(sum(dia["available"] for dia in dias), stock.QTY_PRECISION)
	return {
		"found": True,
		"request": request,
		"fabric": card["fabric"],
		"colour": row["colour"],
		"hex": row["hex"],
		"uom": card["uom"],
		"available": available,
		"in_stock": flt(sum(dia["in_stock"] for dia in dias), stock.QTY_PRECISION),
		"asked": request["quantity"],
		"verdict": _verdict(available, request["quantity"], row["status"]),
		"short_by": max(flt(request["quantity"] - available, stock.QTY_PRECISION), 0),
		"dias": dias,
	}


def _best_card(cards: list[dict], unit: str) -> dict | None:
	"""The most ordered card in the asked unit. With no unit a fabric (sold by weight) comes before
	its collars and cuffs (sold in pieces), which share its name."""
	wants_pieces = unit == "pcs"
	in_unit = [card for card in cards if _in_pieces(card["uom"]) == wants_pieces]
	return next(iter(in_unit or cards), None)


def _in_pieces(uom: str) -> bool:
	return (uom or "").strip().lower() in PIECE_UNITS


def _verdict(available: float, asked: float, status: str) -> str:
	if available <= 0:
		return "Out of stock"
	if not asked:
		return "In stock" if status == "Available" else "Low stock"
	return "Can supply" if available >= asked else "Short"
