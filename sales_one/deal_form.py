"""What the New deal form adds to CRM's own deal: its products, its lead source, an existing ERPNext
customer and the salesperson's Sales Person. create.deal makes the deal with CRM's create_deal."""

import frappe
from frappe import _
from frappe.utils import flt

from sales_one import customer_setup, scope
from sales_one.activity import DEAL
from sales_one.capture import add_products, item_names
from sales_one.crm_lines import ITEM_FIELD, ITEM_NAME_FIELD

# Pranera CRM's fields on CRM Deal: its Sales Person and its ERPNext customer
SALES_PERSON_FIELD = "custom_sales_person"
CUSTOMER_FIELD = "custom_customer"
PRODUCT_KEYS = (
	"product_code",
	"product_name",
	"qty",
	"rate",
	"amount",
	"net_amount",
	ITEM_FIELD,
	ITEM_NAME_FIELD,
)


def can_pick_customer() -> bool:
	"""The form asks for an existing customer only where the deal can keep it."""
	return customer_setup.wizard_available() or frappe.get_meta(DEAL).has_field(CUSTOMER_FIELD)


def products(items: list[dict]) -> dict:
	"""The deal's products and totals, ready for create_deal. A deal needs at least one."""
	if not items:
		frappe.throw(_("Add at least one product to the deal."))
	names = item_names(items)
	for index, row in enumerate(items, start=1):
		if row["item_code"] not in names:
			frappe.throw(_("Product {0}: item {1} wasn't found.").format(index, row["item_code"]))
	# add_products fills a record; this one is only a holder for the rows
	holder = frappe.new_doc(DEAL)
	add_products(holder, items, names)
	return {
		"products": [
			{key: row.get(key) for key in PRODUCT_KEYS if row.get(key) is not None} for row in holder.products
		],
		"total": holder.total,
		"net_total": holder.net_total,
	}


def customer(name: str | None) -> dict:
	"""The existing ERPNext customer the deal is for, as create_deal's field, when one was picked."""
	if not name:
		return {}
	if not can_pick_customer():
		frappe.throw(_("A customer can't be picked on a deal on this site."))
	if not frappe.db.exists("Customer", name):
		frappe.throw(_("Customer {0} wasn't found. Pick one from the list.").format(name))
	frappe.get_doc("Customer", name).check_permission("read")
	return {CUSTOMER_FIELD: name} if frappe.get_meta(DEAL).has_field(CUSTOMER_FIELD) else {}


def finish(deal: str, customer_name: str | None):
	"""After CRM made the deal: link the customer the way the wizard does, and fill the Sales Person."""
	if customer_name and customer_setup.wizard_available():
		customer_setup.link_customer(deal, customer_name)
	_fill_sales_person(deal)


def expected_value(typed: float, totals: dict) -> float:
	"""The typed expected value, else the products' total before tax."""
	return typed or flt(totals.get("net_total")) or flt(totals.get("total"))


def _fill_sales_person(deal: str):
	"""The salesperson's own Sales Person, when Pranera CRM didn't fill the customer's (its validate
	takes the first Sales Person of the customer's Sales Team)."""
	if not frappe.get_meta(DEAL).has_field(SALES_PERSON_FIELD):
		return
	person = scope.sales_person_of(frappe.session.user)
	if not person or frappe.db.get_value(DEAL, deal, SALES_PERSON_FIELD):
		return
	doc = frappe.get_doc(DEAL, deal)
	doc.set(SALES_PERSON_FIELD, person)
	scope.save(doc)
