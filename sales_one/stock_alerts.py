"""Notify me when back in stock: a Sales Person on an out-of-stock colour asks to be told when it has
stock to sell again. Every 15 minutes the watched colours are read; one whose Available is above 0 tells
the user once (the header bell), and the alert switches off.

The numbers are sales_one/stock_board.py's. A user sees and changes only their own alerts.
"""

import frappe
from frappe import _
from frappe.utils import add_to_date, flt, now_datetime

from sales_one import access, notify, stock_board

ALERT = "Sales One Stock Alert"
ENQUIRY = "Sales One Stock Enquiry"
WATCHING = "Watching"
SENT = "Sent"
CANCELLED = "Cancelled"
MAX_WATCHING = 50
ALERTS_A_MINUTE = 30
# alerts that were sent or stopped are kept this long, for the team to see what was asked
KEEP_DAYS = 90


def is_watching(user: str, fabric: str, colour: str | None) -> bool:
	return bool(_watching(user, fabric, colour))


def set_alert(user: str, fabric: str, colour: str | None, on: bool) -> bool:
	"""Start or stop watching a colour for the user. Returns whether it is watched now."""
	colour = colour or ""
	current = _watching(user, fabric, colour)
	if not on:
		if current:
			_close(current, {"status": CANCELLED})
		return False
	if current:
		return True
	row = _row(fabric, colour)
	if flt(row["available"]) > 0:
		frappe.throw(
			_("{0} in {1} has stock to sell now.").format(row["fabric"], row["colour"] or _("no colour"))
		)
	if frappe.db.count(ALERT, {"user": user, "status": WATCHING}) >= MAX_WATCHING:
		frappe.throw(_("You are waiting on {0} colours already. Stop one first.").format(MAX_WATCHING))
	doc = frappe.get_doc(
		{
			"doctype": ALERT,
			"user": user,
			"fabric": row["fabric"],
			"colour": row["colour"] or "",
			"uom": row["uom"],
			"status": WATCHING,
			"watched_on": now_datetime(),
		}
	)
	# the app's own record of the user's request: users have no role on it
	doc.insert(ignore_permissions=True)
	# two taps at once (two phones) can both get here: the older alert stays, the extra goes
	for extra in _all_watching(user, row["fabric"], row["colour"])[1:]:
		_close(extra, {"status": CANCELLED})
	return True


def check():
	"""Scheduled every 15 minutes: tell the users whose watched colours have stock to sell again."""
	# get_all: the job reads every user's alerts; each is checked for its user before it is sent
	alerts = frappe.get_all(
		ALERT, filters={"status": WATCHING}, fields=["name", "user", "fabric", "colour", "uom"]
	)
	if not alerts:
		return
	by_fabric = {}
	for alert in alerts:
		by_fabric.setdefault(alert.fabric, []).append(alert)
	for fabric, waiting in by_fabric.items():
		# one fabric that fails is undone, logged and tried again next time; the others still go out
		frappe.db.savepoint("stock_alerts_fabric")
		try:
			_check_fabric(fabric, waiting)
		except Exception:
			frappe.db.rollback(save_point="stock_alerts_fabric")
			frappe.log_error(title=f"Stock alerts for {fabric} failed")


def _check_fabric(fabric: str, waiting: list):
	rows = stock_board.rows_of([(fabric, alert.colour or "") for alert in waiting])
	for alert in waiting:
		row = rows.get((fabric, alert.colour or ""))
		if row and flt(row["available"]) > 0:
			_tell(alert, row)


def delete_old():
	"""Daily: alerts sent or stopped more than KEEP_DAYS ago go."""
	frappe.db.delete(
		ALERT,
		{
			"status": ["in", (SENT, CANCELLED)],
			"modified": ["<", add_to_date(now_datetime(), days=-KEEP_DAYS)],
		},
	)


def _tell(alert, row):
	"""Send the alert once, then switch it off. A user who left Sales One only has it switched off."""
	_close(alert.name, {"status": SENT, "sent_on": now_datetime(), "available": flt(row["available"])})
	if not frappe.db.get_value("User", alert.user, "enabled") or not access.can_use(alert.user):
		return
	notify.back_in_stock(alert.user, alert.name, _line(alert), _message(alert, row))


def _message(alert, row) -> str:
	"""'Back in stock. 800 Kg available.', and the customer of the user's open enquiry for it."""
	text = _("Back in stock. {0} available.").format(_figure(row["available"], alert.uom))
	asked = frappe.get_all(
		ENQUIRY,
		filters={"user": alert.user, "fabric": alert.fabric, "colour": alert.colour or "", "status": "Open"},
		fields=["customer_name", "customer", "quantity", "uom"],
		order_by="enquired_on desc",
		limit=1,
	)
	if asked and (asked[0].customer_name or asked[0].customer):
		enquiry = asked[0]
		text += " " + _("{0} asked for {1}.").format(
			enquiry.customer_name or enquiry.customer, _figure(enquiry.quantity, enquiry.uom or alert.uom)
		)
	return text


def _line(alert) -> str:
	return f"{alert.fabric} · {alert.colour}" if alert.colour else alert.fabric


def _figure(amount, uom: str | None) -> str:
	figure = f"{flt(amount, 3):,.3f}".rstrip("0").rstrip(".")
	return f"{figure} {uom}" if uom else figure


def _close(name: str, values: dict):
	doc = frappe.get_doc(ALERT, name)
	doc.update(values)
	# the app's own record: users have no role on it, and it is the user's own or the job's
	doc.save(ignore_permissions=True)


def _all_watching(user: str, fabric: str, colour: str | None) -> list[str]:
	return frappe.get_all(
		ALERT,
		filters={"user": user, "fabric": fabric, "colour": colour or "", "status": WATCHING},
		order_by="creation asc",
		pluck="name",
	)


def _watching(user: str, fabric: str, colour: str | None) -> str | None:
	return frappe.db.get_value(
		ALERT, {"user": user, "fabric": fabric, "colour": colour or "", "status": WATCHING}, "name"
	)


def _row(fabric: str | None, colour: str | None) -> dict:
	"""The colour row with today's numbers, so an alert names stock the user can read."""
	pair = (str(fabric or ""), str(colour or ""))
	row = stock_board.rows_of([pair]).get(pair)
	if not row:
		frappe.throw(
			_("{0} in {1} is not a stock line you can see.").format(pair[0], pair[1] or _("no colour"))
		)
	return row
