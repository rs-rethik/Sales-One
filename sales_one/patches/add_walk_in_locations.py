"""Sales One's capture form offers walk-in locations from Sales One Settings: start with Pranera's four
(the CRM document, M1). Runs only while the list is empty, so it never overwrites a manager's edits."""

import frappe

LOCATIONS = ("HO", "JV", "Mahim", "Sholapur")


def execute():
	settings = frappe.get_single("Sales One Settings")
	if settings.walk_in_locations:
		return
	for location in LOCATIONS:
		settings.append("walk_in_locations", {"location": location})
	settings.save(ignore_permissions=True)  # a patch, run by the system
