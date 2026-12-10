"""Stock for sales people: find an item, see how much is in each warehouse and in which batches.

ERPNext holds the stock; this module only reads it. Every enabled stock item and every warehouse is
shown (the user's choice). Two numbers per warehouse:
- in stock: the physical quantity (Bin.actual_qty);
- available: in stock minus what submitted Sales Orders still hold (Bin.reserved_qty), never below 0.
"""

import unicodedata
from bisect import bisect_right

import frappe
from frappe import _
from frappe.query_builder import Order
from frappe.query_builder.functions import Concat_ws, Count, Sum
from frappe.utils import flt, strip_html
from frappe.utils.caching import redis_cache

PAGE = 20
MAX_BATCHES = 50
# items a batch-number search adds to the Stock list
MAX_BATCH_MATCHES = 20
# Stock ledgers leave tiny remainders (0.0003 kg) in warehouses that are in fact empty.
QTY_PRECISION = 3
ITEM_FIELDS = ["name", "item_name", "item_group", "stock_uom", "image", "has_batch_no", "description"]
# Pranera's own Item fields, read where the site has them: the name the item is sold under, and its HSN
OPTIONAL_ITEM_FIELDS = ["commercial_name", "gst_hsn_code", "color", "width"]
# what a Sales Person searches stock by, each word in any of them: "mars cuff z greige 14.5"
SEARCH_FIELDS = ["name", "item_name", "commercial_name", "color", "width"]
# a catalogue card shows the start of the description; the item's sheet shows all of it
SHORT_DESCRIPTION = 140
ITEM_FILTERS = {"disabled": 0, "is_stock_item": 1, "has_variants": 0}
# the lead form's catalogue: only what is sold (the Stock page still finds every stock item)
CATALOGUE_FILTERS = {**ITEM_FILTERS, "is_sales_item": 1}
ITEM_GROUP = "Item Group"
# a search lists the groups with the most items; the tree's own level lists all of its groups
MAX_GROUPS = 40
MAX_GROUP_NODES = 1000
# the categories' item counts: a new item shows in them within this time
GROUP_COUNT_KEY = "sales_one_catalogue_group_counts"
GROUP_COUNT_TTL = 600
# the catalogue's orders: items with stock free to sell first (most first), or by name
SORTS = ("stock", "name")
# summing every Bin takes seconds on a big site: a job ranks the items every 5 minutes (hooks.py) and
# the ranking is kept a little longer, so a Sales Person never waits for it; the quantities the cards
# show are read fresh
STOCK_ORDER_TTL = 900
# in-stock items read per query while filling a page of the unfiltered list
RANKED_CHUNK = 200


def item_code_prefix() -> str:
	"""Sales One lists only the items whose code starts with this (Sales One Settings; empty: all)."""
	return (frappe.get_cached_doc("Sales One Settings").get("item_code_prefix") or "").strip()


def shown(filters: dict) -> dict:
	"""The filters with the item code prefix added. Keyed on item_code (the same value as name), so
	callers can still add their own name filter."""
	prefix = item_code_prefix()
	if not prefix:
		return filters
	return {**filters, "item_code": ["like", _escaped(prefix) + "%"]}


def prefix_criterion(field):
	"""For a qb query: ``field`` starts with the item code prefix, or None when no prefix is set."""
	prefix = item_code_prefix()
	return field.like(_escaped(prefix) + "%") if prefix else None


def item_cards(item_codes: list[str]) -> list:
	"""The items as the Stock page's cards show them, in the given order: names, photo, colour, width,
	unit and their stock totals. get_list keeps the user's Item permissions."""
	return _with_stock_and_rate(_items_in_order(item_codes))


def search(text: str, start: int = 0) -> dict:
	"""Stock items whose code or name matches the text, with their totals over all warehouses."""
	pattern = _like_pattern(text)
	if not pattern:
		return {"rows": [], "more": False}
	rows = frappe.get_list(
		"Item",
		filters=shown(ITEM_FILTERS),
		or_filters={"item_code": ["like", pattern], "item_name": ["like", pattern]},
		fields=item_fields(),
		order_by="item_name asc",
		start=start,
		limit_page_length=PAGE + 1,
	)
	more = len(rows) > PAGE
	return {"rows": _with_stock_and_rate(rows[:PAGE]), "more": more}


def stock_list(text: str | None = None, start: int = 0) -> dict:
	"""The Stock page: every stock item, or those matching the text, with stock free to sell first
	(most first), then the rest by name, with totals over all warehouses. The text also finds a batch
	number: its item is listed, with the batch it matched."""
	words = _search_words(text)
	if words:
		found = _batches_matching(text)
		matches = _items_matching(words)
		for code in found:
			matches.setdefault(code, "")
		names, more = _searched_page(matches, start)
	else:
		found = {}
		names, more = _stock_first(shown(ITEM_FILTERS), None, start)
	rows = _with_stock_and_rate(_items_in_order(names))
	for row in rows:
		row.batch_no = found.get(row.name)
	return {"rows": rows, "more": more}


def _search_words(text: str | None) -> list[str]:
	"""The typed words, ready for LIKE: invisible characters dropped, % and _ taken literally."""
	words = [word.replace("%", "").replace("_", r"\_") for word in visible(text).split()]
	return [word for word in words if word]


def _items_matching(words: list[str]) -> dict[str, str]:
	"""{item: item name} for the stock items with every word somewhere in their code, name, commercial
	name, colour or width, in any order. One query over the joined fields; the caller checks Item
	permission on the page."""
	item = frappe.qb.DocType("Item")
	meta = frappe.get_meta("Item")
	searched = Concat_ws(" ", *[item[f] for f in SEARCH_FIELDS if f == "name" or meta.has_field(f)])
	query = frappe.qb.from_(item).select(item.name, item.item_name)
	for field, value in ITEM_FILTERS.items():
		query = query.where(item[field] == value)
	for word in words:
		query = query.where(searched.like(f"%{word}%"))
	if (starts := prefix_criterion(item.item_code)) is not None:
		query = query.where(starts)
	return dict(query.run())


def _searched_page(matches: dict[str, str], start: int) -> tuple[list[str], bool]:
	"""One page of the matches ({item: item name}): stock free to sell first, most first, then the
	rest by name, checked against the user's Item permissions a chunk at a time."""
	position = {code: index for index, code in enumerate(in_stock_order())}
	stocked = sorted((code for code in matches if code in position), key=position.get)
	rest = sorted((code for code in matches if code not in position), key=lambda c: matches[c].lower())
	page, _passed = _ranked_page(shown(ITEM_FILTERS), stocked + rest, start)
	return page[:PAGE], len(page) > PAGE


def _batches_matching(text: str) -> dict:
	"""{item: batch number} for the batches whose number starts with the text: a batch number is typed
	from its start, and a prefix uses the index where a match anywhere scans every batch. Batch read is
	not given to sales roles; only batch numbers and their item leave here, and the items still go
	through get_list."""
	prefix = visible(text).strip().replace("%", "").replace("_", r"\_")
	if not prefix:
		return {}
	found = {}
	for batch in frappe.get_all(
		"Batch",
		filters={"name": ["like", f"{prefix}%"], "disabled": 0},
		fields=["name", "item"],
		order_by="name asc",
		limit=MAX_BATCH_MATCHES,
	):
		found.setdefault(batch.item, batch.name)
	return found


def catalogue(
	text: str | None = None, item_group: str | None = None, start: int = 0, sort: str = "stock"
) -> dict:
	"""The product catalogue the lead form shows like a shop: every sales item, or those matching the
	text, in one item group (with the groups under it) or all, with stock totals and the list rate.
	sort "stock": the items with stock free to sell first, most first, then the rest by name."""
	if sort not in SORTS:
		frappe.throw(_("Sort the catalogue by stock or by name, not {0}.").format(sort))
	filters = shown(CATALOGUE_FILTERS)
	if item_group:
		filters["item_group"] = ["descendants of (inclusive)", item_group]
	pattern = _like_pattern(text or "")
	or_filters = {"item_code": ["like", pattern], "item_name": ["like", pattern]} if pattern else None
	if sort == "stock":
		names, more = _stock_first(filters, or_filters, start)
		return {"rows": _with_stock_and_rate(_items_in_order(names)), "more": more}
	rows = _items_by_name(filters, or_filters, start, PAGE + 1)
	return {"rows": _with_stock_and_rate(rows[:PAGE]), "more": len(rows) > PAGE}


def _stock_first(filters: dict, or_filters: dict | None, start: int) -> tuple[list[str], bool]:
	"""One page of item names: the matching items with stock free to sell, most first, then the rest
	by name. get_list keeps the user's Item permissions; only the order comes from the cached ranking."""
	ranked = in_stock_order()
	if or_filters:
		page = _matches_stock_first(filters, or_filters, ranked, start)
	else:
		page, stocked_before = _ranked_page(filters, ranked, start)
		if len(page) <= PAGE:
			rest = {**filters, "name": ["not in", ranked]} if ranked else filters
			page += _items_by_name(
				rest, None, max(start - stocked_before, 0), PAGE + 1 - len(page), pluck="name"
			)
	return page[:PAGE], len(page) > PAGE


def _matches_stock_first(filters: dict, or_filters: dict, ranked: list[str], start: int) -> list[str]:
	"""A search: every matching item in one query, then in stock order. Filtering by the text first is
	quick; filtering by the thousands of ranked names is not."""
	matches = frappe.get_list(
		"Item",
		filters=filters,
		or_filters=or_filters,
		fields=["name", "item_name"],
		order_by="item_name asc",
		limit_page_length=0,
	)
	position = {code: index for index, code in enumerate(ranked)}
	stocked = sorted((m.name for m in matches if m.name in position), key=position.get)
	rest = [m.name for m in matches if m.name not in position]
	return (stocked + rest)[start : start + PAGE + 1]


def _ranked_page(filters: dict, ranked: list[str], start: int) -> tuple[list[str], int]:
	"""Walks the ordered item names a chunk at a time, keeping those the user may see, until the page
	is full, instead of checking every name. Returns the page and how many names it kept."""
	allowed = []
	for offset in range(0, len(ranked), RANKED_CHUNK):
		chunk = ranked[offset : offset + RANKED_CHUNK]
		kept = set(frappe.get_list("Item", filters={**filters, "name": ["in", chunk]}, pluck="name"))
		allowed += [code for code in chunk if code in kept]
		if len(allowed) > start + PAGE:
			return allowed[start : start + PAGE + 1], len(allowed)
	return allowed[start : start + PAGE + 1], len(allowed)


def _items_by_name(filters: dict, or_filters: dict | None, start: int, limit: int, pluck=None) -> list:
	return frappe.get_list(
		"Item",
		filters=filters,
		or_filters=or_filters,
		fields=None if pluck else item_fields(),
		pluck=pluck,
		order_by="item_name asc",
		start=start,
		limit_page_length=limit,
	)


def _items_in_order(names: list[str]) -> list[frappe._dict]:
	if not names:
		return []
	rows = {
		row.name: row
		for row in frappe.get_list("Item", filters={"name": ["in", names]}, fields=item_fields())
	}
	return [rows[name] for name in names if name in rows]


def refresh_stock_order():
	"""Scheduled: ranks the items again before the kept ranking runs out."""
	in_stock_order.clear_cache()
	in_stock_order()


@redis_cache(ttl=STOCK_ORDER_TTL)
def in_stock_order() -> list[str]:
	"""Every item with stock free to sell (in stock minus reserved, over all warehouses), most first.
	The same for every user: callers check Bin read permission first."""
	stock_bin = frappe.qb.DocType("Bin")
	available = Sum(stock_bin.actual_qty - stock_bin.reserved_qty)
	return (
		frappe.qb.from_(stock_bin)
		.select(stock_bin.item_code)
		.where(stock_bin.actual_qty > 0)
		.groupby(stock_bin.item_code)
		.having(available > 10**-QTY_PRECISION)
		.orderby(available, order=Order.desc)
		.orderby(stock_bin.item_code)
	).run(pluck=True)


def item_groups(parent: str | None = None, text: str | None = None) -> dict:
	"""The catalogue's categories, from the Item Group tree (thousands of groups, so never all at once):
	- no text: the groups right under ``parent`` (the top of the tree when none), with the trail of
	  groups from the top down to ``parent``;
	- text: any group whose name has it, the ones with the most items first (MAX_GROUPS of them).
	Each row has how many catalogue items it holds, its sub-groups' included; empty groups are left out.
	"""
	group = frappe.qb.DocType(ITEM_GROUP)
	pattern = _like_pattern(text or "")
	if pattern:
		where, parent = group.name.like(pattern), None
	else:
		parent = parent or _top_group()
		where = group.parent_item_group == parent
	nodes = (
		frappe.qb.from_(group)
		.select(group.name, group.is_group, group.lft, group.rgt)
		.where(where)
		.orderby(group.name)
		.limit(MAX_GROUP_NODES)
	).run(as_dict=True)
	counts = _item_counts([node.name for node in nodes])
	rows = [
		{"name": node.name, "is_group": node.is_group, "count": counts[node.name]}
		for node in nodes
		if counts.get(node.name)
	]
	rows.sort(key=lambda row: -row["count"])
	return {
		"parent": parent,
		"trail": _trail(parent),
		"rows": rows[:MAX_GROUPS] if pattern else rows,
	}


def _top_group() -> str | None:
	return frappe.db.get_value(ITEM_GROUP, {"parent_item_group": ["in", ["", None]]}, "name")


def _trail(name: str | None) -> list[str]:
	"""The groups from just under the top of the tree down to ``name``, for the sheet's breadcrumb."""
	if not name:
		return []
	bounds = frappe.db.get_value(ITEM_GROUP, name, ["lft", "rgt"])
	if not bounds:
		return []
	group = frappe.qb.DocType(ITEM_GROUP)
	chain = (
		frappe.qb.from_(group)
		.select(group.name)
		.where((group.lft <= bounds[0]) & (group.rgt >= bounds[1]))
		.where(group.parent_item_group.isnotnull() & (group.parent_item_group != ""))
		.orderby(group.lft)
	).run(pluck=True)
	return chain


def _item_counts(names: list[str]) -> dict:
	"""{group: catalogue items in it and in every group under it} for these groups."""
	totals = _group_totals()
	return {name: totals.get(name, 0) for name in names}


def _group_totals() -> dict:
	"""{group: catalogue items in it and under it} for the whole Item Group tree, kept for
	GROUP_COUNT_TTL. Two small queries (items per group, the tree's lft and rgt) and one pass: in lft
	order a group and everything under it are one run, so its total is a difference of running sums.
	Read for the system: only counts, and the API checks Item read first (api/stock.py)."""
	cached = frappe.cache.get_value(GROUP_COUNT_KEY, expires=True)
	if cached is not None:
		return cached
	item = frappe.qb.DocType("Item")
	query = (
		frappe.qb.from_(item)
		.select(item.item_group, Count(item.name))
		.where((item.disabled == 0) & (item.is_stock_item == 1) & (item.has_variants == 0))
		.where(item.is_sales_item == 1)
		.groupby(item.item_group)
	)
	if (starts := prefix_criterion(item.item_code)) is not None:
		query = query.where(starts)
	direct = dict(query.run())
	group = frappe.qb.DocType(ITEM_GROUP)
	nodes = frappe.qb.from_(group).select(group.name, group.lft, group.rgt).orderby(group.lft).run()
	lfts = [lft for _name, lft, _rgt in nodes]
	running = [0]
	for name, _lft, _rgt in nodes:
		running.append(running[-1] + direct.get(name, 0))
	totals = {}
	for index, (name, _lft, rgt) in enumerate(nodes):
		last = bisect_right(lfts, rgt)  # the groups whose lft is within this group's range
		totals[name] = running[last] - running[index]
	frappe.cache.set_value(GROUP_COUNT_KEY, totals, expires_in_sec=GROUP_COUNT_TTL)
	return totals


def lines_for(item_codes: list[str]) -> list[frappe._dict]:
	"""The enabled items among the codes, as search rows (stock totals and list rate), in their order."""
	if not item_codes:
		return []
	rows = {
		row.name: row
		for row in frappe.get_list(
			"Item", filters={"name": ["in", item_codes], "disabled": 0}, fields=item_fields()
		)
	}
	return _with_stock_and_rate([rows[code] for code in dict.fromkeys(item_codes) if code in rows])


def _with_stock_and_rate(rows: list[frappe._dict]) -> list[frappe._dict]:
	totals = _totals([row.name for row in rows])
	rates = selling_rates([row.name for row in rows])
	for row in rows:
		row.description = description_of(row, SHORT_DESCRIPTION)
		row.update(totals.get(row.name) or _quantities(0, 0))
		row.rate = rates.get(row.name)
	return rows


def selling_rates(item_codes: list[str]) -> dict:
	"""{item: rate} from the default selling price list. Sales User can't open Item Price, but
	ERPNext's own quotation form fills in this rate for anyone who may make a quotation, so the same
	people get it here."""
	if not item_codes:
		return {}
	if not (frappe.has_permission("Quotation", "create") or frappe.has_permission("Item Price", "read")):
		return {}
	price_list = frappe.db.get_single_value("Selling Settings", "selling_price_list") or "Standard Selling"
	return {
		row.item_code: row.price_list_rate
		for row in frappe.get_all(
			"Item Price",
			filters={"price_list": price_list, "item_code": ["in", item_codes], "selling": 1},
			fields=["item_code", "price_list_rate"],
			order_by="valid_from asc",
		)
	}


def item_stock(item_code: str) -> dict:
	"""One item and its stock in every warehouse that has some, most first."""
	item = _item(item_code)
	bins = _bins([item_code])
	warehouses = [
		{"warehouse": b.warehouse, "warehouse_name": b.warehouse_name, **_quantities(b.actual, b.reserved)}
		for b in bins
		if _has_stock(b.actual, b.reserved)
	]
	warehouses.sort(key=lambda w: (-w["available"], -w["in_stock"], w["warehouse_name"] or ""))
	total = _quantities(sum(b.actual for b in bins), sum(b.reserved for b in bins))
	item.description = description_of(item)
	return {**item, **total, "rate": selling_rates([item_code]).get(item_code), "warehouses": warehouses}


def batches(item_code: str, warehouse: str | None = None, first: str | None = None) -> dict:
	"""The batches of the item that hold stock, most first: in the one warehouse, or in all of them
	with what each warehouse holds of each batch. The batch `first` (one searched for) leads."""
	item = _item(item_code)
	if not item.has_batch_no:
		frappe.throw(_("Item {0} isn't kept in batches.").format(item_code))
	# Batch read is not given to sales roles; the caller may read stock levels (checked in the API),
	# and only batch numbers, warehouses and quantities leave this function.
	held = {}
	for row in _batch_quantities(item_code, warehouse):
		batch_no, qty = row.get("batch_no"), flt(row.get("qty"))
		if batch_no:
			places = held.setdefault(batch_no, {})
			places[row.get("warehouse")] = places.get(row.get("warehouse"), 0) + qty
	rows = [_batch_row(batch_no, places) for batch_no, places in held.items()]
	rows = [row for row in rows if row["qty"] > 0]
	rows.sort(key=lambda r: (r["batch_no"] != first, -r["qty"], r["batch_no"]))
	shown = rows[:MAX_BATCHES]
	if not warehouse:
		_name_warehouses(shown)
	return {"rows": shown, "total": len(rows), "stock_uom": item.stock_uom}


def _batch_quantities(item_code: str, warehouse: str | None) -> list[dict]:
	"""ERPNext's batch quantities. For every warehouse, name the ones that hold the item (from its
	Bins): with no warehouse ERPNext reads all the item's ledger entries, seconds on a big site."""
	from erpnext.stock.doctype.batch.batch import get_batch_qty
	from erpnext.stock.doctype.serial_and_batch_bundle.serial_and_batch_bundle import (
		get_batch_qty_for_stock,
	)

	if warehouse:
		return get_batch_qty(item_code=item_code, warehouse=warehouse) or []
	frappe.has_permission("Batch", "select", throw=True)
	holding = [b.warehouse for b in _bins([item_code]) if flt(b.actual) > 0]
	if not holding:
		return []
	return get_batch_qty_for_stock(item_code=item_code, warehouse=holding) or []


def _batch_row(batch_no: str, places: dict) -> dict:
	warehouses = [
		{"warehouse": name, "qty": flt(qty, QTY_PRECISION)}
		for name, qty in places.items()
		if name and flt(qty, QTY_PRECISION) > 0
	]
	warehouses.sort(key=lambda w: -w["qty"])
	return {"batch_no": batch_no, "qty": flt(sum(places.values()), QTY_PRECISION), "warehouses": warehouses}


def _name_warehouses(rows: list[dict]):
	"""Adds each warehouse's display name, in one query."""
	codes = {w["warehouse"] for row in rows for w in row["warehouses"]}
	if not codes:
		return
	names = dict(
		frappe.get_all(
			"Warehouse",
			filters={"name": ["in", list(codes)]},
			fields=["name", "warehouse_name"],
			as_list=True,
		)
	)
	for row in rows:
		for place in row["warehouses"]:
			place["warehouse_name"] = names.get(place["warehouse"]) or place["warehouse"]


def _item(item_code: str) -> frappe._dict:
	rows = frappe.get_list(
		"Item", filters={"name": item_code, "is_stock_item": 1}, fields=item_fields(), limit_page_length=1
	)
	if not rows:
		frappe.throw(_("Stock item {0} wasn't found, or you can't see it.").format(item_code))
	return rows[0]


def item_fields() -> list[str]:
	meta = frappe.get_meta("Item")
	return ITEM_FIELDS + [field for field in OPTIONAL_ITEM_FIELDS if meta.has_field(field)]


def description_of(item, limit: int | None = None) -> str:
	"""The Item's description as plain text, cut to ``limit`` characters. Empty when it only repeats the
	name, as ERPNext fills it with the item name when it is left empty."""
	text = " ".join(strip_html(item.description or "").split())
	if text in (item.item_name, item.name, item.get("commercial_name")):
		return ""
	if limit and len(text) > limit:
		return text[: limit - 1].rstrip() + "…"
	return text


def _totals(item_codes: list[str]) -> dict:
	sums = {}
	for b in _bins(item_codes):
		actual, reserved = sums.get(b.item_code, (0, 0))
		sums[b.item_code] = (actual + b.actual, reserved + b.reserved)
	return {code: _quantities(*values) for code, values in sums.items()}


def _bins(item_codes: list[str]) -> list[frappe._dict]:
	"""Stock per item and warehouse, one query. Callers check Bin read permission first."""
	if not item_codes:
		return []
	stock_bin = frappe.qb.DocType("Bin")
	warehouse = frappe.qb.DocType("Warehouse")
	return (
		frappe.qb.from_(stock_bin)
		.left_join(warehouse)
		.on(warehouse.name == stock_bin.warehouse)
		.select(
			stock_bin.item_code,
			stock_bin.warehouse,
			warehouse.warehouse_name,
			stock_bin.actual_qty.as_("actual"),
			stock_bin.reserved_qty.as_("reserved"),
		)
		.where(
			stock_bin.item_code.isin(item_codes)
			& ((stock_bin.actual_qty != 0) | (stock_bin.reserved_qty != 0))
		)
	).run(as_dict=True)


def _quantities(actual: float, reserved: float) -> dict:
	in_stock = flt(actual, QTY_PRECISION)
	reserved = flt(reserved, QTY_PRECISION)
	return {"in_stock": in_stock, "reserved": reserved, "available": max(flt(in_stock - reserved), 0)}


def _has_stock(actual: float, reserved: float) -> bool:
	return bool(flt(actual, QTY_PRECISION) or flt(reserved, QTY_PRECISION))


def visible(text: str | None) -> str:
	"""The text without invisible format characters (zero-width spaces and the like), which a code
	copied from a web page or a chat can carry, so a pasted batch number still matches."""
	return "".join(char for char in (text or "") if unicodedata.category(char) != "Cf")


def _escaped(text: str) -> str:
	"""The text for LIKE, taken literally: % dropped, _ escaped."""
	return visible(text).replace("%", "").replace("_", r"\_")


def _like_pattern(text: str) -> str:
	"""'pc matte navy' matches 'PC MATTE COLLAR NAVY': the words in order, anything between."""
	words = [word.replace("%", "").replace("_", r"\_") for word in visible(text).split()]
	words = [word for word in words if word]
	return f"%{'%'.join(words)}%" if words else ""
