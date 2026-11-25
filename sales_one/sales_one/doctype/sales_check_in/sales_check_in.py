# Copyright (c) 2026, Aerele Technologies and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.query_builder import Order
from frappe.utils import add_days, format_time, get_datetime, getdate, now_datetime

WORK_MODES = ("Field", "Office", "Customer First", "Work From Home")


class SalesCheckIn(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		accuracy: DF.Float
		client_id: DF.Data | None
		device_time: DF.Datetime | None
		employee: DF.Link | None
		full_name: DF.Data | None
		latitude: DF.Float
		log_type: DF.Literal["In", "Out"]
		longitude: DF.Float
		note: DF.SmallText | None
		time: DF.Datetime
		user: DF.Link
		work_mode: DF.Literal["", "Field", "Office", "Customer First", "Work From Home"]
	# end: auto-generated types

	def __setup__(self):
		# Frappe would fill this from the user's defaults; empty means the user has no Employee record.
		self.dont_update_if_missing = ["employee"]

	def before_insert(self):
		# Who and when come from the server, never from the phone.
		self.user = frappe.session.user
		self.time = now_datetime()
		self.employee = frappe.db.get_value("Employee", {"user_id": self.user, "status": "Active"}, "name")

	def validate(self):
		if not self.is_new():
			frappe.throw(_("A check-in can't be changed after it is saved."))
		self.validate_location()
		self.validate_work_mode()
		self.validate_order_of_the_day()

	def validate_location(self):
		if self.latitude is None or self.longitude is None or (not self.latitude and not self.longitude):
			if not location_required():
				self.latitude = self.longitude = self.accuracy = None
				return
			frappe.throw(_("We couldn't get your location. Turn on location for this app and try again."))
		if not (-90 <= self.latitude <= 90 and -180 <= self.longitude <= 180):
			frappe.throw(
				_("The location {0}, {1} is not a real place. Try again.").format(
					self.latitude, self.longitude
				)
			)

	def validate_work_mode(self):
		if self.log_type == "Out":
			return
		if self.work_mode not in WORK_MODES:
			frappe.throw(_("Choose how you work today: {0}.").format(", ".join(_(m) for m in WORK_MODES)))

	def validate_order_of_the_day(self):
		# Lock the user's row so two taps at the same moment can't both start the day.
		frappe.db.get_value("User", self.user, "name", for_update=True)
		last = last_log(self.user, getdate(self.time))
		if self.log_type == "In" and last and last.log_type == "In":
			frappe.throw(_("You already started your day at {0}.").format(format_time(last.time, "HH:mm")))
		if self.log_type == "Out" and not (last and last.log_type == "In"):
			frappe.throw(_("Start your day before you end it."))


def location_required() -> bool:
	"""Location is required unless the site config says otherwise (`sales_one_location_optional`).

	Meant for local development, where the site runs on http and browsers refuse to share a location.
	"""
	return not frappe.conf.get("sales_one_location_optional")


def last_log(user: str, day) -> frappe._dict | None:
	"""The user's latest check-in or check-out on the given day."""
	start = get_datetime(day)
	sci = frappe.qb.DocType("Sales Check In")
	rows = (
		frappe.qb.from_(sci)
		.select(sci.name, sci.log_type, sci.time, sci.work_mode)
		.where((sci.user == user) & (sci.time >= start) & (sci.time < add_days(start, 1)))
		.orderby(sci.time, order=Order.desc)
		.orderby(sci.creation, order=Order.desc)
		.limit(1)
	).run(as_dict=True)
	return rows[0] if rows else None
