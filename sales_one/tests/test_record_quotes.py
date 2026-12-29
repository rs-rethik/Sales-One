from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import nowdate

from sales_one import documents, record
from sales_one.tests.test_today import make_deal, make_lead

CUSTOMER = "Qzquotes Garments"


class TestRecordQuotes(FrappeTestCase):
	def setUp(self):
		frappe.db.savepoint("record_quotes_test")
		self.addCleanup(frappe.db.rollback, save_point="record_quotes_test")
		# a site without the link fields: "title" stands in for them
		fields = {doctype: documents.deal_field(doctype) or "title" for doctype in documents.DEAL_FIELDS}
		links = patch.dict(documents.DEAL_FIELDS, fields)
		links.start()
		self.addCleanup(links.stop)
		self.deal = make_deal("Administrator", CUSTOMER)
		self.other = make_deal("Administrator", CUSTOMER)

	def make(self, doctype: str, name: str, deal: str | None, docstatus: int = 1):
		"""A bare row of the same customer: enough to be listed."""
		party = (
			{"quotation_to": "Customer", "party_name": CUSTOMER}
			if doctype == documents.QUOTATION
			else {"customer": CUSTOMER}
		)
		frappe.get_doc(
			{
				"doctype": doctype,
				"name": name,
				"customer_name": CUSTOMER,
				"transaction_date": nowdate(),
				"docstatus": docstatus,
				documents.DEAL_FIELDS[doctype]: deal,
				**party,
			}
		).db_insert()

	def names(self, doctype: str, name: str) -> set[str]:
		return {row["name"] for row in record.get(doctype, name)["quotes"]}

	def test_only_what_was_made_for_the_deal(self):
		for doctype, short in ((documents.QUOTATION, "Q"), (documents.SALES_ORDER, "O")):
			self.make(doctype, f"QZ-{short}-MINE", self.deal)
			self.make(doctype, f"QZ-{short}-OTHER", self.other)
			self.make(doctype, f"QZ-{short}-LOOSE", None)
			self.make(doctype, f"QZ-{short}-CANCELLED", self.deal, docstatus=2)
		self.assertEqual(self.names("CRM Deal", self.deal), {"QZ-Q-MINE", "QZ-O-MINE"})
		self.assertEqual(self.names("CRM Deal", self.other), {"QZ-Q-OTHER", "QZ-O-OTHER"})

		lead = make_lead("Administrator", "Qzquotes Lead")
		self.assertEqual(self.names("CRM Lead", lead), set())
		frappe.db.set_value("CRM Deal", self.deal, "lead", lead)
		self.assertEqual(self.names("CRM Lead", lead), {"QZ-Q-MINE", "QZ-O-MINE"})
