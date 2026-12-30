"""Reports asked for in words, built by Jarvis (sales_one/jarvis_chat.py).

Jarvis never gives the numbers. A skill, SKILL, asks it to end its reply with the report's recipe, and Sales
One checks that recipe and reads the data itself, as the user (sales_one/report_recipe.py)."""

import frappe
from frappe import _
from frappe.utils import nowdate

from sales_one import jarvis_chat
from sales_one.report_recipe import OPERATORS, TIMESPANS, Recipe

PER_MINUTE = 10
MAX_QUESTION = 500
MAX_CONTEXT = 6000
SKILL = "sales-report-builder"
BLOCK = "report-recipe"
SKILL_DESCRIPTION = "Builds or changes a table report for a Sales One user from what they ask for."
SKILL_INSTRUCTIONS = """A sales person describes a report in the Sales One app. You write its recipe; the app checks it, reads the data as that person and shows the table. Read only: never create or change a record for this skill.

End every reply that makes or changes a report with one block, exactly in this form, as valid JSON:

```{block}
{{
  "title": "Orders by customer this quarter",
  "doctype": "Sales Order",
  "columns": [
    {{"value": "customer_name", "label": "Customer"}},
    {{"value": "sum(items.stock_qty)", "label": "Kg"}},
    {{"value": "sum(items.base_amount)", "label": "Value"}}
  ],
  "filters": [["transaction_date", "within", "this quarter"], ["docstatus", "is", 1]],
  "sort": {{"column": 2, "descending": true}}
}}
```

The recipe:
- "doctype" is the kind of record the report is about, by its exact DocType name. Never a child table: for lines, use the record they are on.
- A column's "value" is a fieldname, or a formula. Look the fieldnames up in the DocType, custom fields included; never guess one.
- A dot follows a Link field ("customer.territory") or goes into a child table by its table field ("items.item_code"). They combine: "items.item_code.item_group". Only one child table in a report.
- A formula uses + - * / and sum(), count(), avg(), min(), max() of number fields: "sum(items.base_amount) / sum(items.stock_qty)". count() counts the records; count(customer) counts different customers.
- When any column is a total, the report adds up by all the other columns. Leave the totals out for a plain list.
- With a child table in the report, add up its own fields (items.base_amount), never the whole record's (base_grand_total): that would count it once for every line.
- Never add up a field of a linked record.
- Add "by": "day", "month", "quarter" or "year" to a date column to group by that period.
- Amounts are shown in the company's currency. Use the base_ field of an amount where there is one.
- A filter is [value, operator, what]. Operators: text {text}; a link or choice {pick} (a list of values for "is"); number {number}; date {date}; "docstatus" is 0 (draft), 1 (submitted) or 2 (cancelled).
- For a period use "within" and one of: {timespans}. For other dates use >= and <= with YYYY-MM-DD.
- A filter on a total is allowed: ["sum(items.stock_qty)", ">=", 500].
- For "my" records, filter the user field (owner, deal_owner, lead_owner) with the value "me".
- "sort" gives the column's place, counted from 0.
- At most 20 columns and 20 filters.

How sales is kept here:
- Leads are "CRM Lead" (lead_owner), deals are "CRM Deal" (deal_owner, organization, status, deal_value). Quotations are "Quotation", orders "Sales Order", bills "Sales Invoice".
- "Orders", "sales" and "bills" mean submitted ones (docstatus 1) unless drafts are asked for.
- An Item is one fabric in one colour and one dia: its commercial_name is the fabric, color the colour, width the dia. Reach them from lines with items.item_code.commercial_name.
- Quantity in kg is stock_qty on the lines.

How to answer:
- One or two short plain sentences saying what the report shows. No tables and no numbers from the data: the app shows them.
- When the message holds the report on the screen, change that recipe as asked and keep the rest of it.
- When it says why a recipe was refused, write one without that fault.
- If something is unclear, choose the likeliest meaning and say what you chose. If the data isn't in this system, say so and leave the block out."""


def is_ready(user: str | None = None) -> bool:
	return jarvis_chat.is_ready(SKILL, user)


def ask(
	question: str,
	conversation: str | None = None,
	recipe: dict | str | None = None,
	problem: str | None = None,
) -> dict:
	"""Ask Jarvis for a report, or for a change to ``recipe``, the one on the screen. ``problem`` is why
	the last one was refused."""
	question = (question or "").strip()[:MAX_QUESTION]
	if not question:
		frappe.throw(_("Say what the report should show."))
	_require_jarvis()
	words = [question, f"(Today is {nowdate()}.)"]
	if recipe:
		clean = frappe.as_json(Recipe(recipe).clean, indent=None)
		if len(clean) <= MAX_CONTEXT:
			words.append(f"The report on the screen now:\n{clean}")
	if problem:
		words.append(f"The last recipe was refused: {str(problem).strip()[:MAX_QUESTION]}")
	return jarvis_chat.send(SKILL, "\n\n".join(words), conversation)


def answer(conversation: str, message: str) -> dict:
	"""Jarvis's reply, with the recipe it wrote, or ``problem``: why that recipe can't be used."""
	_require_jarvis()
	shown, content = jarvis_chat.reply(conversation, message)
	if not shown["done"]:
		return shown
	shown.update({"recipe": None, "problem": ""})
	asked = jarvis_chat.block(BLOCK, content)
	if asked is None:
		if f"```{BLOCK}" in content:
			shown["problem"] = _("Jarvis's report couldn't be read. Ask again.")
		return shown
	kept = len(frappe.local.message_log)
	try:
		shown["recipe"] = Recipe(asked).clean
	except (frappe.ValidationError, frappe.PermissionError) as error:
		shown["problem"] = str(error)
		# told on the page, not as an error of this request
		del frappe.local.message_log[kept:]
	return shown


def install_skill() -> str:
	"""Create Jarvis's report skill for Sales One users, or bring its instructions up to date. Run it once
	on a site with Jarvis: bench --site <site> execute sales_one.report_jarvis.install_skill"""
	return jarvis_chat.install_skill(SKILL, SKILL_DESCRIPTION, instructions())


def instructions() -> str:
	kinds = {kind: ", ".join(OPERATORS[kind]) for kind in ("text", "pick", "number", "date")}
	return SKILL_INSTRUCTIONS.format(block=BLOCK, timespans=", ".join(TIMESPANS), **kinds)


def _require_jarvis() -> None:
	if not is_ready():
		frappe.throw(
			_("Asking for a report needs Jarvis and its report skill on this site."), frappe.PermissionError
		)
