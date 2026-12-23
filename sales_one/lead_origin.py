"""Where a lead was made: the phone's GPS position and the IP address of the request.

Both are kept on the lead in hidden fields (Sales One's fixtures), for the office to check later. No
form shows them. The position is the phone's to give: a user who refuses it, or a phone with no fix,
still saves the lead, with the IP address only. On mobile data the IP is the carrier's shared address.
"""

import frappe
from frappe.utils import flt

LATITUDE = "custom_created_latitude"
LONGITUDE = "custom_created_longitude"
ACCURACY = "custom_created_accuracy"
IP_ADDRESS = "custom_created_ip"
IP_LENGTH = 45  # an IPv6 address at its longest
# a worse fix than this isn't a place: the accuracy is left empty and the position is still kept
MAX_ACCURACY_METRES = 100000


def set_on(lead, position: dict | None = None):
	"""Keep the position the phone sent and the request's IP address on a new lead."""
	if not lead.meta.has_field(IP_ADDRESS):
		return
	lead.set(IP_ADDRESS, (frappe.local.request_ip or "")[:IP_LENGTH] or None)
	spot = _spot(position)
	if spot:
		lead.update({LATITUDE: spot[0], LONGITUDE: spot[1], ACCURACY: spot[2]})


def _spot(position) -> tuple | None:
	"""The latitude, longitude and accuracy in metres, or None when what came isn't a place on Earth.
	A wrong position never stops the lead."""
	if not isinstance(position, dict):
		return None
	try:
		latitude, longitude = float(position.get("latitude")), float(position.get("longitude"))
		accuracy = float(position.get("accuracy") or 0)
	except (TypeError, ValueError):
		return None
	# NaN fails both comparisons, so it is refused here too
	if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
		return None
	if not 0 < accuracy <= MAX_ACCURACY_METRES:
		accuracy = None
	return flt(latitude, 7), flt(longitude, 7), accuracy and round(accuracy)
