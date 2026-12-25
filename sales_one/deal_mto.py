"""A deal's made-to-order lines: the fabric lines of 300 kg and more, which the mill makes for the
customer instead of sending from stock.

Saving a deal for a customer raises one MTO request for each such line (stock_requests.py), with the
deal's "Delivery wanted by" date as its needed-by date. A deal for a new customer has no ERPNext
customer yet: its requests are raised when the customer is set up. The sales head gives the delivery
date; until then the deal page reads "MTO date pending".
"""

import frappe
from frappe import _
from frappe.utils import flt, getdate, nowdate

from sales_one import scope, stock_requests
from sales_one.activity import DEAL
from sales_one.customer_setup import customer_of_deal

# the Stock brief: 300 kg and above is made to order (frontend utils/stockRequest.js MTO_FROM_KG)
MTO_FROM_KG = 300
WEIGHT_UNITS = {"kg", "kgs"}
DELIVERY_FIELD = "sales_one_delivery_wanted_by"
REQUEST_FIELDS = ["name", "fabric", "colour", "quantity", "uom", "status", "needed_by", "delivery_date"]


def ensure_fields():
	"""The deal's "Delivery wanted by" date. Safe to run on every migrate."""
	from frappe.custom.doctype.custom_field.custom_field import create_custom_field

	if frappe.db.table_exists(DEAL) and not frappe.db.has_column(DEAL, DELIVERY_FIELD):
		create_custom_field(
			DEAL,
			{
				"fieldname": DELIVERY_FIELD,
				"label": "Delivery Wanted By",
				"fieldtype": "Date",
				"insert_after": "expected_closure_date",
				"no_copy": 1,
			},
		)


def checked_date(value) -> str | None:
	"""The "Delivery wanted by" date from the form: optional, and not in the past."""
	if not value:
		return None
	date = getdate(value)
	if date < getdate(nowdate()):
		frappe.throw(_("Delivery wanted by can't be in the past. Pick today or a later day."))
	return str(date)


def is_made_to_order(qty: float, uom: str | None) -> bool:
	return str(uom or "").strip().lower() in WEIGHT_UNITS and flt(qty) >= MTO_FROM_KG


def lines(deal) -> list[dict]:
	"""The deal's made-to-order lines: {fabric, colour, quantity, uom, note}."""
	codes = [row.product_code for row in deal.get("products") or [] if row.product_code]
	if not codes:
		return []
	items = {
		item.name: item
		for item in frappe.get_all(
			"Item",
			filters={"name": ["in", codes]},
			fields=["name", "item_name", "commercial_name", "color", "stock_uom", "width"],
		)
	}
	found = []
	for row in deal.products:
		item = items.get(row.product_code)
		if not item or not item.commercial_name or not is_made_to_order(row.qty, item.stock_uom):
			continue
		found.append(
			{
				"fabric": item.commercial_name,
				"colour": item.color or "",
				"quantity": flt(row.qty),
				"uom": item.stock_uom,
				"note": _("For deal {0}: {1}").format(deal.name, item.item_name or item.name),
			}
		)
	return found


def requests_of(name: str) -> list[dict]:
	# get_all: users have no role on MTO requests; the caller may read the deal they belong to
	return frappe.get_all(
		stock_requests.MTO, filters={"deal": name}, fields=REQUEST_FIELDS, order_by="creation asc"
	)


def request(deal, customer: str) -> list[str]:
	"""Raise the deal's MTO requests for the customer, once: nothing when the deal has some already."""
	if not customer:
		return []
	# the wizard and "Send MTO request" can come together: one at a time per deal
	frappe.db.get_value(DEAL, deal.name, "name", for_update=True)
	if frappe.db.exists(stock_requests.MTO, {"deal": deal.name}):
		return []
	user = deal.get("deal_owner") or frappe.session.user
	needed_by = deal.get(DELIVERY_FIELD)
	names = []
	for line in lines(deal):
		try:
			names.append(
				stock_requests.request_mto(user, {**line, "needed_by": needed_by}, customer, deal=deal.name)
			)
		except frappe.ValidationError as e:
			frappe.throw(
				_("{0} {1}: the MTO request couldn't be raised. {2}").format(
					line["fabric"], line["colour"], str(e)
				),
				type(e),
			)
	return names


def raise_pending(name: str, customer: str | None = None) -> dict:
	"""After the customer set-up: the MTO requests of a deal saved for a new customer."""
	scope.check_mine(DEAL, name, _("send this deal's MTO request"))
	deal = frappe.get_doc(DEAL, name)
	customer = customer or customer_of_deal(deal)
	if not customer:
		frappe.throw(_("Set up the customer first: an MTO request is for a customer."))
	needed_by = deal.get(DELIVERY_FIELD)
	if needed_by and getdate(needed_by) < getdate(nowdate()):
		# the wanted date went by before the customer was set up: the request goes without one
		deal.db_set(DELIVERY_FIELD, None)
	return {"requests": request(deal, customer)}


def of_deal(deal, customer: str | None) -> dict | None:
	"""The deal page's MTO panel: the requests and their dates, or the lines still waiting."""
	requests = requests_of(deal.name)
	waiting = [] if requests else lines(deal)
	if not requests and not waiting:
		return None
	return {
		"delivery_wanted_by": deal.get(DELIVERY_FIELD),
		"requests": requests,
		"lines": waiting,
		"waits_for_customer": bool(waiting) and not customer,
	}
