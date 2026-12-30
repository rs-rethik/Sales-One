"""How much of a Sales Order has been delivered, for the bar on the order's page and on its deal's.

Delivered is what submitted Sales Invoices took against the order. Fabric never weighs exactly what was
ordered, so each line is complete from 95% of its quantity. Lines are judged one by one: too much of one
fabric doesn't make up for another that is missing."""

import frappe
from frappe.utils import flt

from sales_one import documents, stock

SALES_ORDER = "Sales Order"
FIELDS = ["name", "status", "docstatus", "transaction_date", "delivery_date"]
TOLERANCE = 5  # percent, either way
# a line taken off a submitted order is left on it with a quantity of 0.001: not something to deliver
DROPPED = 0.01


def of(deal: str) -> list[dict]:
	"""The deal's orders the user may read, newest first, each with its lines and ``percent``. Only
	quantities come from the invoices, so reading the order is enough."""
	field = documents.deal_field(SALES_ORDER)
	if not field or not frappe.has_permission(SALES_ORDER, "read"):
		return []
	orders = frappe.get_list(
		SALES_ORDER,
		filters={field: deal, "docstatus": ["<", 2]},
		fields=FIELDS,
		order_by="transaction_date desc, creation desc",
		limit_page_length=20,
	)
	return _with_progress(orders)


def of_order(order) -> dict | None:
	"""The same for one submitted order, a document the user may read."""
	if not order.docstatus.is_submitted():
		return None
	found = _with_progress([frappe._dict({field: order.get(field) for field in FIELDS})])
	return found[0] if found else None


def _with_progress(orders: list[dict]) -> list[dict]:
	if not orders:
		return []
	names = [order.name for order in orders]
	lines = frappe.get_all(
		"Sales Order Item",
		filters={"parent": ["in", names], "parenttype": SALES_ORDER},
		fields=["name", "parent", "item_code", "item_name", "stock_qty", "stock_uom"],
		order_by="idx asc",
	)
	texts = stock.texts_of([line.item_code for line in lines])
	for line in lines:
		line.update({**(texts.get(line.item_code) or {}), "item_name": line.item_name})
	invoiced = _invoiced(names)
	found = [
		{**order, **progress([line for line in lines if line.parent == order.name], invoiced, order)}
		for order in orders
	]
	return [order for order in found if order["lines"]]


def _invoiced(orders: list[str]) -> list[dict]:
	"""The invoice rows against these orders that moved goods: a debit note, or a credit note that
	brought no stock back, corrects only the price."""
	item, invoice = frappe.qb.DocType("Sales Invoice Item"), frappe.qb.DocType("Sales Invoice")
	return (
		frappe.qb.from_(item)
		.join(invoice)
		.on(invoice.name == item.parent)
		.select(item.sales_order, item.so_detail, item.item_code, item.stock_qty, invoice.posting_date)
		.where(
			item.sales_order.isin(orders)
			& (invoice.docstatus == 1)
			& (invoice.is_debit_note == 0)
			& ((invoice.is_return == 0) | (invoice.update_stock == 1))
		)
		.orderby(invoice.posting_date)
	).run(as_dict=True)


def progress(lines: list[dict], invoiced: list[dict], order: dict) -> dict:
	"""``lines`` with what was delivered of each, and the order's ``percent``: 100 only when every line
	is complete."""
	rows = [row for row in invoiced if row["sales_order"] == order["name"]]
	delivered = _by_line(lines, rows)
	out, shares = [], []
	for line in lines:
		ordered, got = flt(line["stock_qty"]), flt(delivered[line["name"]], 3)
		if ordered < DROPPED and not got:
			continue
		share = flt(got / ordered * 100, 3) if ordered else 100
		complete = share >= 100 - TOLERANCE
		shares.append((ordered, 100 if complete else max(share, 0)))
		out.append(
			{
				"name": line["name"],
				"item_code": line["item_code"],
				"item_name": line["item_name"],
				"commercial_name": line.get("commercial_name"),
				"description": line.get("description"),
				"uom": line["stock_uom"],
				"ordered": ordered,
				"delivered": got,
				"percent": 100 if complete else int(max(share, 0)),
				"complete": complete,
				"over": share > 100 + TOLERANCE,
			}
		)
	complete = bool(out) and all(line["complete"] for line in out)
	# kilos and pieces don't add up: with both on the order, each line counts the same
	one_unit = len({line["uom"] for line in out}) == 1
	weight = sum(ordered if one_unit else 1 for ordered, _share in shares)
	total = sum((ordered if one_unit else 1) * share for ordered, share in shares)
	return {
		"lines": out,
		"percent": 100 if complete else min(99, int(total / weight)) if weight else 0,
		"complete": complete,
		# no more will be delivered, whatever is left
		"closed": order["status"] == "Closed",
		"last_invoice": str(rows[-1]["posting_date"]) if rows else None,
	}


def _by_line(lines: list[dict], rows: list[dict]) -> dict[str, float]:
	delivered = {line["name"]: 0.0 for line in lines}
	loose = {}
	for row in rows:
		if row["so_detail"] in delivered:
			delivered[row["so_detail"]] += flt(row["stock_qty"])
		else:
			loose[row["item_code"]] = loose.get(row["item_code"], 0) + flt(row["stock_qty"])
	# an invoice line that names the order but not its line: to the lines of its item, filling each
	for item, qty in loose.items():
		same = [line for line in lines if line["item_code"] == item]
		for line in same:
			room = max(flt(line["stock_qty"]) - delivered[line["name"]], 0)
			part = qty if line is same[-1] else min(qty, room)
			delivered[line["name"]] += part
			qty -= part
	return delivered
