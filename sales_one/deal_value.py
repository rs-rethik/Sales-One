"""A deal's value in the CRM's own currency (rupees here), so deals in different currencies can be added,
compared and sorted. Frappe CRM keeps the rate on each deal; its dashboard adds deals up the same way."""

from frappe.query_builder.functions import Coalesce
from pypika.functions import NullIf


def in_base(table):
	"""The qb expression. A deal imported without a rate counts at 1."""
	return Coalesce(table.deal_value, 0) * Coalesce(NullIf(table.exchange_rate, 0), 1)


def base_value(row) -> float:
	"""The same for a deal already read."""
	return (row.deal_value or 0) * (row.exchange_rate or 1)
