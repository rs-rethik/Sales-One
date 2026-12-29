"""The Stock page's board: stock by fabric and colour, for "do we have Mars 200 in navy, and how much?".

A fabric is the items' commercial name; a colour row adds up every item of that fabric and colour (its
dias and finishes). Rows are in the order they sell: most sales orders first. The numbers and the
search are sales_one/stock.py's.
"""

import re

import frappe
from frappe import _
from frappe.query_builder import Order
from frappe.query_builder.functions import Count
from frappe.utils import add_days, flt, nowdate
from frappe.utils.caching import redis_cache

from sales_one import stock

FABRICS_A_PAGE = 8
# a fabric can have hundreds of colours; a colour word in the search narrows them
ROWS_A_FABRIC = 50
# a colour row names its first dias, those with the most to sell; the rest are a count
DIAS_A_ROW = 3
MAX_MATCHES = 5000
MAX_DIAS = 200
MAX_RECENT = 8
CHIPS = 12
# "most ordered" looks at the sales orders of the last days
ORDER_DAYS = 90
CHIPS_TTL = 3600
SETTINGS = "Sales One Settings"
# below these a row is flagged Low, when Sales One Settings leaves them empty
LOW_KGS = 100
LOW_OTHER = 1000
WEIGHT_UNITS = ("kg", "kgs")
FIELDS = ["name", "item_name", "stock_uom"]
OPTIONAL_FIELDS = ["commercial_name", "color", "width"]


def board(text: str | None, start: int = 0, only: dict | None = None) -> dict:
	"""One card per fabric (and unit) for the items the text finds, each with its colour rows. The text
	also finds a batch number: the row of its item says which batch. ``only``: more Item filters."""
	words = stock.search_words(text)
	if not words:
		return {"fabrics": [], "more": False}
	batches = stock.batches_matching(text)
	names = list({*stock.items_matching(words), *batches})
	cards = fabric_cards(read_items({**(only or {}), "name": ["in", names]}), batches)
	return {"fabrics": cards[start : start + FABRICS_A_PAGE], "more": len(cards) > start + FABRICS_A_PAGE}


def recent(pairs: list) -> list[dict]:
	"""The colour rows for the (fabric, colour) pairs the user opened last, with today's numbers, in
	the given order."""
	wanted = [(str(fabric), str(colour)) for fabric, colour in pairs[:MAX_RECENT]]
	rows = rows_of(wanted)
	return [rows[pair] for pair in wanted if pair in rows]


def rows_of(pairs: list[tuple[str, str]]) -> dict:
	"""{(fabric, colour): its colour row with today's numbers}, for the pairs the user may read."""
	if not pairs or not has_fabrics():
		return {}
	items = read_items({"commercial_name": ["in", list({fabric for fabric, _colour in pairs})]})
	rows = {}
	for card in fabric_cards(items, {}, every_row=True):
		for row in card["rows"]:
			rows[(card["fabric"], row["colour"])] = {**row, "fabric": card["fabric"], "uom": card["uom"]}
	return rows


def colour_stock(fabric: str, colour: str, uom: str, only: dict | None = None) -> dict:
	"""The items behind one colour row: each dia (and finish) with its own numbers, most available
	first."""
	items = []
	if has_fabrics():
		filters = {**(only or {}), "stock_uom": uom, "color": colour or ["is", "not set"]}
		# an item without a commercial name goes by its item name, as on its card (fabric_cards)
		items = read_items({**filters, "commercial_name": fabric}, MAX_DIAS) or read_items(
			{**filters, "commercial_name": ["is", "not set"], "item_name": fabric}, MAX_DIAS
		)
	totals = stock.totals([item.name for item in items])
	texts = stock.texts_of([item.name for item in items])
	limits = _low_limits()
	dias = []
	for item in items:
		quantities = totals.get(item.name) or stock.quantities(0, 0)
		dias.append(
			{
				"name": item.name,
				"item_name": item.item_name,
				"description": (texts.get(item.name) or {}).get("description"),
				"width": item.get("width"),
				**quantities,
				"status": _status(quantities["available"], uom, limits),
			}
		)
	dias.sort(key=lambda dia: (-dia["available"], -dia["in_stock"], dia["width"] or ""))
	return {"fabric": fabric, "colour": colour, "uom": uom, "hex": _swatches().of(colour), "dias": dias}


def chips() -> dict:
	"""The quick chips: the fabrics, colours and dias on the most sales orders lately."""
	top = _top_sellers(stock.item_code_prefix())
	swatches = _swatches()
	return {
		"fabrics": top["fabrics"],
		"colours": [{"name": colour, "hex": swatches.of(colour)} for colour in top["colours"]],
		# names cached before the dias were added have none
		"dias": top.get("dias", []),
	}


def has_fabrics() -> bool:
	"""Commercial name and colour are Pranera's own Item fields; a site without them has no fabrics."""
	meta = frappe.get_meta("Item")
	return meta.has_field("commercial_name") and meta.has_field("color")


def read_items(filters: dict, limit: int = MAX_MATCHES) -> list[frappe._dict]:
	"""Stock items the user may read (get_list keeps their Item permissions)."""
	meta = frappe.get_meta("Item")
	return frappe.get_list(
		"Item",
		filters={**stock.shown(stock.ITEM_FILTERS), **filters},
		fields=FIELDS + [f for f in OPTIONAL_FIELDS if meta.has_field(f)],
		limit_page_length=limit,
	)


def fabric_cards(items: list[frappe._dict], batches: dict, every_row: bool = False) -> list[dict]:
	names = [item.name for item in items]
	totals = stock.totals(names)
	orders = _order_counts(names)
	limits = _low_limits()
	swatches = _swatches()
	cards = {}
	for item in items:
		fabric = (item.get("commercial_name") or item.item_name or item.name).strip()
		card = cards.setdefault(
			(fabric.upper(), item.stock_uom),
			{"fabric": fabric, "uom": item.stock_uom, "orders": 0, "rows": {}},
		)
		colour = (item.get("color") or "").strip()
		row = card["rows"].setdefault(
			colour.upper(),
			{
				"colour": colour,
				"in_stock": 0,
				"available": 0,
				"orders": 0,
				"items": 0,
				"item": None,
				"dias": {},
			},
		)
		quantities = totals.get(item.name) or stock.quantities(0, 0)
		# each item's own available is added: one item's held stock doesn't eat another's free stock
		row["in_stock"] = flt(row["in_stock"] + quantities["in_stock"], stock.QTY_PRECISION)
		row["available"] = flt(row["available"] + quantities["available"], stock.QTY_PRECISION)
		row["orders"] += orders.get(item.name, 0)
		row["items"] += 1
		if dia := (item.get("width") or "").strip():
			row["dias"][dia] = row["dias"].get(dia, 0) + quantities["available"]
		row["item"] = item.name if row["items"] == 1 else None
		if item.name in batches:
			row["batch_no"], row["batch_item"] = batches[item.name], item.name
		card["orders"] += orders.get(item.name, 0)
	return [_finished(card, limits, swatches, every_row) for card in _in_selling_order(cards.values())]


def _in_selling_order(cards) -> list[dict]:
	return sorted(cards, key=lambda card: (-card["orders"], card["fabric"].upper(), card["uom"]))


def _finished(card: dict, limits: dict, swatches, every_row: bool) -> dict:
	rows = sorted(
		card["rows"].values(), key=lambda row: (-row["orders"], -row["available"], row["colour"].upper())
	)
	for row in rows:
		row["status"] = _status(row["available"], card["uom"], limits)
		row["hex"] = swatches.of(row["colour"])
		dias = sorted(row["dias"], key=lambda dia: (-row["dias"][dia], dia))
		row["dias"], row["more_dias"] = dias[:DIAS_A_ROW], max(len(dias) - DIAS_A_ROW, 0)
	shown = rows if every_row else rows[:ROWS_A_FABRIC]
	return {"fabric": card["fabric"], "uom": card["uom"], "colours": len(rows), "rows": shown}


def _status(available: float, uom: str, limits: dict) -> str:
	if available <= 0:
		return "Out"
	limit = limits["kgs"] if (uom or "").strip().lower() in WEIGHT_UNITS else limits["other"]
	return "Low" if available < limit else "Available"


def _low_limits() -> dict:
	return {
		"kgs": flt(frappe.db.get_single_value(SETTINGS, "low_stock_kgs")) or LOW_KGS,
		"other": flt(frappe.db.get_single_value(SETTINGS, "low_stock_other")) or LOW_OTHER,
	}


def _order_counts(item_codes: list[str]) -> dict:
	"""{item: submitted sales orders with it in the last ORDER_DAYS days}. Only counts leave here, for
	items the caller already read through get_list, so Sales Order permission isn't asked."""
	if not item_codes:
		return {}
	order, line = frappe.qb.DocType("Sales Order"), frappe.qb.DocType("Sales Order Item")
	return dict(
		frappe.qb.from_(line)
		.join(order)
		.on(order.name == line.parent)
		.select(line.item_code, Count(line.parent).distinct())
		.where(
			(order.docstatus == 1)
			& (order.transaction_date >= add_days(nowdate(), -ORDER_DAYS))
			& line.item_code.isin(item_codes)
		)
		.groupby(line.item_code)
		.run()
	)


@redis_cache(ttl=CHIPS_TTL)
def _top_sellers(prefix: str) -> dict:
	"""The fabrics, colours and dias on the most sales orders lately: names only, the same for every
	user, so they are read once an hour for all."""
	meta = frappe.get_meta("Item")
	return {
		"fabrics": _top("commercial_name", prefix) if meta.has_field("commercial_name") else [],
		"colours": _top("color", prefix) if meta.has_field("color") else [],
		"dias": _top("width", prefix) if meta.has_field("width") else [],
	}


def _top(field: str, prefix: str) -> list[str]:
	order, line = frappe.qb.DocType("Sales Order"), frappe.qb.DocType("Sales Order Item")
	item = frappe.qb.DocType("Item")
	orders = Count(line.parent).distinct()
	query = (
		frappe.qb.from_(line)
		.join(order)
		.on(order.name == line.parent)
		.join(item)
		.on(item.name == line.item_code)
		.select(item[field], orders)
		.where(
			(order.docstatus == 1)
			& (order.transaction_date >= add_days(nowdate(), -ORDER_DAYS))
			& (item[field] != "")
			& item[field].isnotnull()
		)
		.groupby(item[field])
		.orderby(orders, order=Order.desc)
		.limit(CHIPS)
	)
	if prefix:
		query = query.where(item.item_code.like(stock.escaped(prefix) + "%"))
	return [name.strip() for name, _count in query.run()]


class _Swatches:
	"""The colour codes from Sales One Settings, by colour name. "D_TRUE NAVY" has no code of its own,
	so it takes the longest listed name inside it: TRUE NAVY."""

	def __init__(self, codes: dict[str, str]):
		self.codes = codes
		self.longest_first = sorted(codes, key=len, reverse=True)

	def of(self, colour: str | None) -> str | None:
		name = (colour or "").strip().upper()
		if not name:
			return None
		if name in self.codes:
			return self.codes[name]
		words = f" {re.sub(r'[^A-Z0-9]+', ' ', name)} "
		for known in self.longest_first:
			if f" {known} " in words:
				return self.codes[known]
		return None


def _swatches() -> _Swatches:
	# a small list every user's Stock page needs; Settings itself is for managers
	rows = frappe.get_cached_doc(SETTINGS).get("colours") or []
	return _Swatches({row.colour.strip().upper(): row.colour_code for row in rows if row.colour_code})


def parse_pairs(pairs: str, limit: int = MAX_RECENT) -> list:
	"""A list of rows as the page sends it: a JSON list of [fabric, colour] pairs."""
	parsed = frappe.parse_json(pairs)
	if not isinstance(parsed, list) or not all(isinstance(p, list) and len(p) == 2 for p in parsed):
		frappe.throw(_("The list must be pairs of fabric and colour."))
	return parsed[:limit]
