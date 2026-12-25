"""The Stock page shows a colour dot beside each colour name; the codes are in Sales One Settings.
Start the list with the common colours. Names already listed keep their code."""

import frappe

COLOURS = {
	"WHITE": "#F5F5F0",
	"IVORY": "#F3EBD3",
	"OFF WHITE": "#EFEADB",
	"CREAM": "#F1E5BF",
	"BLACK": "#111111",
	"CHARCOAL": "#4A4E57",
	"DARK GREY": "#55585E",
	"GREY": "#8E9196",
	"LIGHT GREY": "#C3C6CA",
	"GREY MELANGE": "#A7A9AC",
	"ANTHRA MELANGE": "#5B5E63",
	"SILVER": "#BFC3C7",
	"NAVY": "#1E2A5A",
	"NAVY BLUE": "#1E2A5A",
	"TRUE NAVY": "#22306B",
	"DARK NAVY": "#141D3F",
	"ROYAL BLUE": "#1F4FBF",
	"IMPERIAL BLUE": "#1B3F8F",
	"RAMA BLUE": "#0E8FA3",
	"SKY BLUE": "#7EC3EA",
	"LIGHT BLUE": "#A9D3EE",
	"TURQUOISE": "#1FB5B0",
	"TEAL": "#0F7C7C",
	"AIR FORCE BLUE": "#4F7396",
	"RED": "#CC1F2D",
	"ARROW RED": "#C8202F",
	"FLAME RED": "#E0331F",
	"MAROON": "#6B1F2E",
	"FRENCH WINE": "#6E1F3A",
	"WINE": "#6E1F3A",
	"PINK": "#F08FB0",
	"FUCHSIA": "#C81E78",
	"ORANGE": "#F0781E",
	"MUSTARD": "#D9A521",
	"YELLOW": "#F4D31F",
	"LEMON YELLOW": "#F2E64A",
	"GOLDEN YELLOW": "#F2B21C",
	"GREEN": "#1F8F4A",
	"PINE GREEN": "#155E4E",
	"BOTTLE GREEN": "#12503C",
	"OLIVE": "#6B6B2E",
	"PARROT GREEN": "#5FBF2E",
	"MINT": "#A6E0C4",
	"PURPLE": "#5E2E8F",
	"VIOLET": "#6B3FA8",
	"LAVENDER": "#B9A6E0",
	"BROWN": "#6B4A2E",
	"COFFEE": "#4A3222",
	"BEIGE": "#D9C7A3",
	"KHAKI": "#B5A67A",
	"GREIGE": "#D8D2C4",
}


def execute():
	settings = frappe.get_single("Sales One Settings")
	listed = {(row.colour or "").strip().upper() for row in settings.colours}
	missing = {name: code for name, code in COLOURS.items() if name not in listed}
	if not missing:
		return
	for name, code in missing.items():
		settings.append("colours", {"colour": name, "colour_code": code})
	settings.save(ignore_permissions=True)  # a patch, run by the system
