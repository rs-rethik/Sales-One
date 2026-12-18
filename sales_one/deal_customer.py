"""A deal for an existing ERPNext customer takes the customer's details.

When a lead becomes a deal for a customer that already exists (the convert wizard picked it), or a
deal is linked to one, the deal gets from the Customer:

- its Customer link;
- its territory and industry, when CRM has a record of the same name (a Customer's Territory and
  Industry Type are ERPNext's own lists, not CRM Territory and CRM Industry);
- its website;
- its primary contact (else its oldest contact) as the deal's main contact. The lead's person stays
  on the deal as a second contact.

The lead's value stays where the Customer has none, or none that maps. Nothing on the Customer changes.
"""

import frappe
from frappe import _

from sales_one import scope
from sales_one.activity import DEAL

CUSTOMER = "Customer"
CONTACT = "Contact"
CUSTOMER_LINKS = ("custom_customer", "erpnext_customer")


def details(customer: str) -> dict:
	"""What a deal takes from the customer: only the values that map to the deal's fields."""
	frappe.get_doc(CUSTOMER, customer).check_permission("read")
	return _details(customer)


def fill(deal: str, customer: str):
	"""Give the deal the customer's details and main contact (scope.save checks write access)."""
	deal_doc = frappe.get_doc(DEAL, deal)
	values = _details(customer)
	for fieldname in CUSTOMER_LINKS:
		if deal_doc.meta.has_field(fieldname):
			deal_doc.set(fieldname, customer)
	for fieldname in ("territory", "industry", "website"):
		if values[fieldname]:
			deal_doc.set(fieldname, values[fieldname])
	if values.contact:
		_make_main_contact(deal_doc, values.contact)
	scope.save(deal_doc)


def _details(customer: str) -> frappe._dict:
	row = frappe.db.get_value(
		CUSTOMER, customer, ["territory", "industry", "website", "customer_primary_contact"], as_dict=True
	)
	if not row:
		frappe.throw(_("Customer {0} does not exist.").format(customer), frappe.DoesNotExistError)
	contact = row.customer_primary_contact or _oldest_contact(customer)
	return frappe._dict(
		territory=_crm_record("CRM Territory", row.territory),
		industry=_crm_record("CRM Industry", row.industry),
		website=row.website,
		contact=_contact(contact) if contact else None,
	)


def _make_main_contact(deal_doc, contact: dict):
	"""The contact becomes the deal's primary contact and its person fields. Frappe fetches the row's
	email and mobile before CRM's validate copies them onto the deal."""
	if contact.name not in [row.contact for row in deal_doc.contacts]:
		deal_doc.append("contacts", {"contact": contact.name})
	for row in deal_doc.contacts:
		row.is_primary = 1 if row.contact == contact.name else 0
	deal_doc.first_name = contact.first_name
	deal_doc.last_name = contact.last_name
	deal_doc.lead_name = contact.full_name


def _crm_record(doctype: str, name: str | None) -> str | None:
	return name if name and frappe.db.exists(doctype, name) else None


def _oldest_contact(customer: str) -> str | None:
	link = frappe.qb.DocType("Dynamic Link")
	contact = frappe.qb.DocType(CONTACT)
	rows = (
		frappe.qb.from_(link)
		.join(contact)
		.on(contact.name == link.parent)
		.select(contact.name)
		.where((link.parenttype == CONTACT) & (link.link_doctype == CUSTOMER) & (link.link_name == customer))
		.orderby(contact.creation)
		.limit(1)
	).run()
	return rows[0][0] if rows else None


def _contact(name: str) -> frappe._dict | None:
	return frappe.db.get_value(
		CONTACT,
		name,
		["name", "first_name", "last_name", "full_name", "mobile_no", "phone", "email_id"],
		as_dict=True,
	)


def keep_main_contact(deal: str, contact: str):
	"""Make a contact already on the deal its main contact again: fill() gives that place to the
	customer's own contact, but the quick deal form asks who the deal is with."""
	deal_doc = frappe.get_doc(DEAL, deal)
	rows = {row.contact: row for row in deal_doc.contacts}
	if contact not in rows or rows[contact].is_primary:
		return
	_make_main_contact(deal_doc, _contact(contact))
	scope.save(deal_doc)
