"""Where a new lead is, and who it goes to.

- Place: the lead form asks for the state and the city as the visitor app's gate does. The city list
  comes from CRM Territory (pranera_visitor's ``city_options``). The place's territory is the one named
  like the city, else like the state (``visitor_territory``, spelling tolerant); without the visitor
  app, the CRM Territory named exactly like the city. The lead gets that territory's region: the one
  right under the tree's root, such as KONGU, ROTN or ROI, as Pranera's other leads have.
- Owner: a Sales Person who makes a lead gets it, with their own Sales Person. Anyone else (an
  office user, a manager who isn't a Sales Person) gives it by the territory: the Territory Manager
  of the lead's territory, else of the nearest territory above it that has one. With no manager up
  the tree, the lead stays with the person who made it.
"""

import frappe

from sales_one import scope
from sales_one.assignment import SALES_PERSON_FIELD

TERRITORY = "CRM Territory"


def options() -> dict:
	"""The lead form's State and City lists: {states, cities: {state: [cities]}, home_state}."""
	cities = _visitor_cities()
	states = _india_states() or sorted(cities)
	by_key = {_key(state): state for state in states}
	return {
		"states": states,
		# the visitor app keys cities by CRM Territory's state names: put them under the list's names
		"cities": {by_key.get(_key(state), state): names for state, names in cities.items()},
		"home_state": by_key.get(_key(_home_state()), ""),
	}


def of_customer(customer: str, addresses: list[dict], gstin: str) -> dict:
	"""{state, city} of an existing customer, read from its address (no outside call): the one with
	this GSTIN, else its primary address, else any. Without an address, its territory when that names
	a place in a state (the visitor app's ``known_place``; a territory like "India" names none)."""
	primary = frappe.db.get_value("Customer", customer, "customer_primary_address")
	row = (
		next((a for a in addresses if (a.get("gstin") or "").upper() == gstin), None)
		or next((a for a in addresses if a.get("name") == primary), None)
		or next(iter(addresses), None)
	)
	if row and (row.get("state") or row.get("city")):
		# a city written with its pincode, "TIRUPUR-641608": the name only
		city = (row.get("city") or "").split("-")[0].strip()
		return _in_lists(row.get("state"), [city])
	if _has_visitor_app():
		from pranera_visitor.crm import known_place

		state, city = known_place(customer=customer)
		if state and city:
			return _in_lists(state, [city])
	return {"state": "", "city": ""}


def of_gst_address(address: dict) -> dict:
	"""{state, city} of a GST portal address: its state, and its district when the city list has it.
	Else the city comes from the pincode (India Post, the convert wizard's lookup), whose district and
	block names are matched against the list one by one. The portal's district goes first: India Post
	still files some towns under their old district (Tiruppur under Coimbatore)."""
	district = address.get("city")
	place = _in_lists(address.get("state"), [district])
	known = options()["cities"].get(place["state"]) or []
	if not district or _closest(district, known) is None:
		place = _in_lists(address.get("state"), [*_pincode_cities(address.get("pincode")), district])
	return place


def _pincode_cities(pincode: str | None) -> list[str]:
	pincode = (pincode or "").strip()
	if not pincode or "pranera_crm" not in frappe.get_installed_apps():
		return []
	from pranera_crm.pincode import pincode_details

	try:
		return pincode_details(pincode).get("cities") or []
	except (frappe.PermissionError, frappe.ValidationError):
		# no Address access, or not a pincode: the district stands in
		return []


def _in_lists(state: str | None, cities: list[str | None]) -> dict:
	"""The state and the first of ``cities`` as the form's lists name them; a city the list doesn't
	have is kept as written (the form takes a typed city)."""
	lists = options()
	state_name = _closest(state, lists["states"]) or (state or "")
	known = lists["cities"].get(state_name) or []
	cities = [c for c in cities if c]
	city = next((found for c in cities if (found := _closest(c, known))), None)
	return {"state": state_name, "city": city or (cities[0].title() if cities else "")}


def _closest(text: str | None, names: list[str]) -> str | None:
	"""The name ``text`` means: the same letters, else a unique 4+ letter start, else close enough
	("Tirupur" → Tiruppur). None when nothing is close."""
	from difflib import SequenceMatcher

	key = _key(text)
	if not key or not names:
		return None
	keys = {_key(name): name for name in names}
	if key in keys:
		return keys[key]
	starts = [name for k, name in keys.items() if k.startswith(key)]
	if len(key) >= 4 and len(starts) == 1:
		return starts[0]
	score, best = max((SequenceMatcher(None, key, k).ratio(), name) for k, name in keys.items())
	return best if score >= 0.8 else None


def territory(state: str | None, city: str | None) -> str | None:
	"""The region of the place's territory: Tiruppur → KONGU, Ernakulam → Kerala → ROI."""
	return region_of(_place_territory(state, city))


def region_of(name: str | None) -> str | None:
	"""The territory right under the tree's root that holds ``name``; ``name`` itself when it is the
	root, or a region already."""
	if not name:
		return None
	bounds = frappe.db.get_value(TERRITORY, name, ["lft", "rgt"])
	if not bounds:
		return None
	lft, rgt = bounds
	table = frappe.qb.DocType(TERRITORY)
	found = (
		frappe.qb.from_(table)
		.select(table.name)
		.where((table.lft <= lft) & (table.rgt >= rgt))
		.where(table.parent_crm_territory.isnotnull() & (table.parent_crm_territory != ""))
		.orderby(table.lft)
		.limit(1)
	).run()
	return found[0][0] if found else name


def place_new_lead(lead, state: str | None, city: str | None):
	"""Set a new lead's territory, owner and Sales Person, made by the session user. CRM assigns and
	shares the lead with its owner when it is inserted."""
	lead.territory = territory(state, city)
	owner, person = owner_for(frappe.session.user, lead.territory)
	lead.lead_owner = owner
	# the customer's Sales Person (Pranera CRM) fills it only when none is set here
	if person and lead.meta.has_field(SALES_PERSON_FIELD):
		lead.set(SALES_PERSON_FIELD, person)


def owner_for(user: str, territory_name: str | None) -> tuple[str, str | None]:
	"""(lead owner, Sales Person) of a new lead made by ``user`` in ``territory_name``."""
	person = scope.sales_person_of(user)
	if person:
		return user, person
	manager = territory_manager(territory_name)
	if manager:
		return manager, scope.sales_person_of(manager)
	return user, None


def territory_manager(name: str | None) -> str | None:
	"""The Territory Manager of the territory, else of the nearest one above it that has one."""
	if not name:
		return None
	bounds = frappe.db.get_value(TERRITORY, name, ["lft", "rgt"])
	if not bounds:
		return None
	lft, rgt = bounds
	table = frappe.qb.DocType(TERRITORY)
	found = (
		frappe.qb.from_(table)
		.select(table.territory_manager)
		.where((table.lft <= lft) & (table.rgt >= rgt) & table.territory_manager.isnotnull())
		.where(table.territory_manager != "")
		.orderby(table.lft, order=frappe.qb.desc)
		.limit(1)
	).run()
	return found[0][0] if found else None


def _place_territory(state: str | None, city: str | None) -> str | None:
	if _has_visitor_app():
		from pranera_visitor.crm import visitor_territory

		return visitor_territory(state or "", city or "")
	return frappe.db.get_value(TERRITORY, {"name": city}) if city else None


def _has_visitor_app() -> bool:
	return "pranera_visitor" in frappe.get_installed_apps()


def _visitor_cities() -> dict:
	if not _has_visitor_app():
		return {}
	from pranera_visitor.crm import city_options

	return city_options()


def _home_state() -> str:
	if not _has_visitor_app():
		return ""
	return (frappe.get_cached_doc("Visitor Settings").home_state or "").strip()


def _india_states() -> list[str]:
	"""India's states as India Compliance names them (through Pranera CRM), or []."""
	if "pranera_crm" not in frappe.get_installed_apps():
		return []
	from pranera_crm.pincode import india_states

	return india_states()


def _key(text: str | None) -> str:
	return "".join(ch for ch in (text or "").lower() if ch.isalpha())
