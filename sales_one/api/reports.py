"""The Reports page's API. The work is in sales_one/report_recipe.py, report_run.py, report_jarvis.py and
saved_reports.py; each checks what the user may read."""

import frappe
from frappe.core.doctype.access_log.access_log import make_access_log
from frappe.rate_limiter import rate_limit
from frappe.utils import nowdate

from sales_one import access, report_fields, report_jarvis, saved_reports
from sales_one.report_run import Report


@frappe.whitelist(methods=["GET"])
def get_reports() -> list[dict]:
	"""The user's own saved reports."""
	access.require_user()
	return saved_reports.listed(frappe.session.user)


@frappe.whitelist(methods=["GET"])
def get_saved(name: str) -> dict:
	"""A saved report's recipe. It is checked when it runs."""
	access.require_user()
	return saved_reports.recipe(name, frappe.session.user)


@frappe.whitelist(methods=["POST"])
def run(recipe: dict | str, start: int = 0, limit: int = 0) -> dict:
	"""A page of a report, with the count and totals of all of it. It only reads, but a recipe can be
	longer than an address may be."""
	access.require_user()
	return Report(recipe).page(start, limit)


@frappe.whitelist(methods=["POST"])
def save(recipe: dict | str, title: str, name: str | None = None) -> dict:
	access.require_user()
	return saved_reports.save(frappe.session.user, recipe, title, name)


@frappe.whitelist(methods=["POST"])
def delete(name: str):
	access.require_user()
	saved_reports.delete(name, frappe.session.user)


@frappe.whitelist(methods=["POST"])
def export(recipe: dict | str):
	"""The whole report as an Excel file. Every user may export what they can see in the app (Desk's own
	export right stays off for the Sales One roles), and each export is kept in the Access Log."""
	access.require_user()
	report = Report(recipe)
	content = report.excel()
	clean = report.recipe.clean
	make_access_log(
		doctype=clean["doctype"],
		method="sales_one.api.reports.export",
		file_type="Excel",
		report_name=clean["title"],
		filters=frappe.as_json(clean["filters"]),
		columns=frappe.as_json(clean["columns"]),
	)
	frappe.response["filename"] = f"{frappe.scrub(clean['title'])[:80]}_{nowdate()}.xlsx"
	frappe.response["filecontent"] = content
	frappe.response["type"] = "binary"


@frappe.whitelist(methods=["GET"])
def get_doctypes() -> list[dict]:
	"""What a report can be made of."""
	access.require_user()
	return report_fields.doctypes(frappe.session.user)


@frappe.whitelist(methods=["GET"])
def get_fields(doctype: str, path: str = "") -> list[dict]:
	"""The fields to pick from, or with ``path`` the ones a link or a table of lines leads to."""
	access.require_user()
	return report_fields.fields(doctype, frappe.session.user, path)


@frappe.whitelist(methods=["POST"])
def describe(doctype: str, texts: list | str) -> dict:
	"""The label, kind and conditions of the fields and formulas of a report."""
	access.require_user()
	return report_fields.described(doctype, frappe.session.user, frappe.parse_json(texts))


@frappe.whitelist(methods=["GET"])
def get_choices(doctype: str, path: str) -> list[dict]:
	"""The values a field has on the user's records, for its filter."""
	access.require_user()
	return report_fields.choices(doctype, path, frappe.session.user)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=report_jarvis.PER_MINUTE, seconds=60)
def ask(
	question: str,
	conversation: str | None = None,
	recipe: dict | str | None = None,
	problem: str | None = None,
) -> dict:
	"""Ask Jarvis for a report or a change to the one on the screen (sales_one/report_jarvis.py)."""
	access.require_user()
	return report_jarvis.ask(question, conversation, recipe, problem)


@frappe.whitelist(methods=["GET"])
def get_answer(conversation: str, message: str) -> dict:
	"""Jarvis's reply, with the report's recipe once it is done."""
	access.require_user()
	return report_jarvis.answer(conversation, message)
