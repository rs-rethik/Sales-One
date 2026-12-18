"""Which leads and deals a Sales One user reaches.

Frappe's own records decide it: the user's roles, the Sales Person tree (Sales Person → Employee →
User) and the CRM Territory tree (a territory's manager). Nothing is stored here.

- Sales One Manager (and System Manager): every record.
- Everyone else reaches a lead or deal that is theirs (owner or assigned), or whose territory is in
  their region. A region is the territories of the nearest person above them in the Sales Person tree
  who manages a CRM Territory, with everything under those territories; a Regional Manager's region is
  the territories they manage themselves.
- A Sales One Regional Manager also reaches the records of the Sales Persons below them, wherever
  those are, and may give a record to someone else.

Frappe CRM's own permission hook lets a user read only what they own or are assigned, and Frappe joins
hooks with AND, so it cannot be widened from here. Sales One therefore reads leads and deals through
``rows`` and ``check_access`` (role gate, the doctype's role permissions, then this scope), and saves a
record it has checked with ``save``.
"""

import frappe
from frappe import _
from frappe.query_builder import Criterion

LEAD = "CRM Lead"
DEAL = "CRM Deal"
OWNER = {LEAD: "lead_owner", DEAL: "deal_owner"}
REGIONAL = "Sales One Regional Manager"
ALL_RECORDS = ("Sales One Manager", "System Manager")
CACHE_PREFIX = "sales_one_scope:"
CACHE_SECONDS = 600


def get(user: str | None = None) -> frappe._dict:
	"""The user's scope: ``everything``, or the ``users`` and ``territories`` whose records they reach."""
	user = user or frappe.session.user
	cached = frappe.cache.get_value(CACHE_PREFIX + user, expires=True)
	if cached:
		return frappe._dict(cached)
	scope = _build(user)
	frappe.cache.set_value(CACHE_PREFIX + user, scope, expires_in_sec=CACHE_SECONDS)
	return scope


def clear(doc=None, method=None):
	"""A Sales Person, CRM Territory, Employee or User changed: everyone's scope is worked out again."""
	frappe.cache.delete_keys(CACHE_PREFIX)


def _build(user: str) -> frappe._dict:
	roles = frappe.get_roles(user)
	everything = user == "Administrator" or bool(set(ALL_RECORDS) & set(roles))
	regional = REGIONAL in roles
	person = _sales_person(user)
	scope = frappe._dict(
		everything=everything,
		regional=regional or everything,
		sales_person=person.name if person else None,
		users=[user],
		territories=[],
	)
	if everything:
		return scope
	head = user if regional else _region_head(person)
	scope.territories = _territories_of(head) if head else []
	if regional and person:
		scope.users = sorted({user, *_users_below(person)})
	return scope


def region(user: str) -> list[str]:
	"""The CRM Territories that make the user's region, as their region's head manages them: the
	user's own for a regional manager, else those of the nearest head above them."""
	head = user if REGIONAL in frappe.get_roles(user) else _region_head(_sales_person(user))
	if not head:
		return []
	return frappe.get_all(
		"CRM Territory", filters={"territory_manager": head}, pluck="name", order_by="name asc"
	)


def _sales_person(user: str):
	employees = frappe.get_all("Employee", filters={"user_id": user}, pluck="name")
	if not employees:
		return None
	rows = frappe.get_all(
		"Sales Person",
		filters={"employee": ["in", employees], "enabled": 1},
		fields=["name", "lft", "rgt"],
		limit=1,
	)
	return rows[0] if rows else None


def sales_person_of(user: str) -> str | None:
	"""The user's Sales Person (through their Employee), or None."""
	person = _sales_person(user)
	return person.name if person else None


def _user_of_sales_person():
	"""The join that turns Sales Persons into their users: Sales Person → Employee → user_id."""
	person, employee = frappe.qb.DocType("Sales Person"), frappe.qb.DocType("Employee")
	query = frappe.qb.from_(person).join(employee).on(employee.name == person.employee)
	return query.where(employee.user_id.isnotnull() & (employee.user_id != "")), person, employee


def _region_head(person) -> str | None:
	"""The nearest person above in the Sales Person tree who manages a CRM Territory."""
	if not person:
		return None
	query, sales_person, employee = _user_of_sales_person()
	above = (
		query.select(employee.user_id)
		.where((sales_person.lft < person.lft) & (sales_person.rgt > person.rgt))
		.orderby(sales_person.lft, order=frappe.qb.desc)
		.run(pluck=True)
	)
	if not above:
		return None
	managers = set(
		frappe.get_all(
			"CRM Territory", filters={"territory_manager": ["in", above]}, pluck="territory_manager"
		)
	)
	return next((user for user in above if user in managers), None)


def _territories_of(manager: str) -> list[str]:
	"""The CRM Territories the user manages, with every territory under them."""
	managed = frappe.get_all("CRM Territory", filters={"territory_manager": manager}, fields=["lft", "rgt"])
	if not managed:
		return []
	territory = frappe.qb.DocType("CRM Territory")
	inside = Criterion.any([(territory.lft >= row.lft) & (territory.rgt <= row.rgt) for row in managed])
	return frappe.qb.from_(territory).select(territory.name).where(inside).run(pluck=True)


def _users_below(person) -> list[str]:
	query, sales_person, employee = _user_of_sales_person()
	return (
		query.select(employee.user_id)
		.where(
			(sales_person.lft > person.lft) & (sales_person.rgt < person.rgt) & (sales_person.enabled == 1)
		)
		.run(pluck=True)
	)


# --- the one filter and the one guard -----------------------------------------------------------


def condition(doctype: str, user: str | None = None, mine: bool = False):
	"""The qb condition for the leads or deals the user reaches (None: every record). ``mine`` narrows
	it to the records that are the user's own (owner or assigned)."""
	scope = get(user)
	table = frappe.qb.DocType(doctype)
	if mine:
		return _theirs(doctype, table, [user or frappe.session.user])
	if scope.everything:
		return None
	reached = _theirs(doctype, table, scope.users)
	if scope.territories:
		reached = reached | table.territory.isin(scope.territories)
	return reached


def _theirs(doctype: str, table, users: list[str]):
	todo = frappe.qb.DocType("ToDo")
	assigned = (
		frappe.qb.from_(todo)
		.select(todo.reference_name)
		.where((todo.reference_type == doctype) & (todo.status == "Open") & todo.allocated_to.isin(users))
	)
	return table[OWNER[doctype]].isin(users) | table.name.isin(assigned)


def query(doctype: str, fields: list[str], user: str | None = None, mine: bool = False):
	"""A qb query over the leads or deals the user reaches; the caller adds its own filters. It checks
	the role's read right first, as get_list would."""
	_require(doctype, "read")
	table = frappe.qb.DocType(doctype)
	built = frappe.qb.from_(table).select(*[table[field] for field in fields])
	reached = condition(doctype, user, mine)
	return (built.where(reached) if reached is not None else built), table


def can(doctype: str, name: str, ptype: str = "read", user: str | None = None) -> bool:
	"""Whether the user reaches this lead or deal with this right. Never raises."""
	if doctype not in OWNER or not name or not frappe.has_permission(doctype, ptype, user=user):
		return False
	table = frappe.qb.DocType(doctype)
	found = frappe.qb.from_(table).select(table.name).where(table.name == name)
	reached = condition(doctype, user)
	if reached is not None:
		found = found.where(reached)
	return bool(found.limit(1).run())


def check_access(doctype: str, name: str, ptype: str = "read", user: str | None = None):
	"""Stop unless the user reaches this lead or deal. A record outside their scope and a record that
	doesn't exist give the same answer, so names can't be guessed."""
	_require(doctype, ptype)
	if not can(doctype, name, ptype, user):
		kind = _("deal") if doctype == DEAL else _("lead")
		frappe.throw(
			_("The {0} {1} isn't in your leads and deals. Ask your manager if it should be.").format(
				kind, name
			),
			frappe.PermissionError,
		)


def doc(doctype: str, name: str, ptype: str = "read"):
	"""The lead or deal, once ``check_access`` passes."""
	check_access(doctype, name, ptype)
	return frappe.get_doc(doctype, name)


def save(record):
	"""Save a lead or deal the user reaches. Frappe CRM's hook allows a save only to the owner or an
	assignee, so after ``check_access`` this one save skips it; the change is in the record's history
	under the user's name, as any save is."""
	check_access(record.doctype, record.name, "write")
	record.flags.ignore_permissions = True  # checked just above: role right and Sales One scope
	record.save()
	return record


def is_mine(doctype: str, name: str, user: str | None = None) -> bool:
	"""Whether the user owns the lead or deal or is assigned to it."""
	table = frappe.qb.DocType(doctype)
	found = frappe.qb.from_(table).select(table.name).where(table.name == name)
	return bool(found.where(_theirs(doctype, table, [user or frappe.session.user])).limit(1).run())


def check_mine(doctype: str, name: str, action: str):
	"""Some steps run in Frappe CRM's own code, which takes them only from the owner or an assignee."""
	check_access(doctype, name, "write")
	if get().everything or is_mine(doctype, name):
		return
	owner = frappe.db.get_value(doctype, name, OWNER[doctype])
	frappe.throw(
		_("Only {0} can {1}. A regional manager can give it to you first.").format(
			frappe.utils.get_fullname(owner) if owner else _("the person it is assigned to"), action
		),
		frappe.PermissionError,
	)


def reaches(user: str | None = None) -> list[dict]:
	"""The lists the Pipeline offers this user, in order."""
	scope = get(user)
	wide = _("All") if scope.everything else _("My team") if scope.regional else _("My region")
	offered = [{"value": "mine", "label": _("Mine")}]
	if scope.everything or scope.territories or len(scope.users) > 1:
		offered.append({"value": "team", "label": wide})
	if scope.regional:
		offered.append({"value": "unassigned", "label": _("Unassigned")})
		offered.append({"value": "reassign", "label": _("Needs reassignment")})
	return offered


def narrow(found, table, doctype: str, reach: str):
	"""Add a Pipeline list's own filter to a ``query``: unassigned, or owned by someone who left."""
	owner = table[OWNER[doctype]]
	if reach == "unassigned":
		return found.where(owner.isnull() | (owner == ""))
	if reach == "reassign":
		user = frappe.qb.DocType("User")
		gone = frappe.qb.from_(user).select(user.name).where(user.enabled == 0)
		return found.where(owner.isin(gone))
	return found


def assignees(user: str | None = None) -> list[dict]:
	"""Who a record can be given to: the team for a Regional Manager, every Sales One user for a
	manager."""
	scope = get(user)
	if not scope.regional:
		return []
	filters = {"enabled": 1}
	if scope.everything:
		holders = frappe.get_all(
			"Has Role", filters={"parenttype": "User", "role": ["like", "Sales One%"]}, pluck="parent"
		)
		filters["name"] = ["in", holders or [""]]
	else:
		filters["name"] = ["in", scope.users]
	return frappe.get_all("User", filters=filters, fields=["name", "full_name"], order_by="full_name asc")


def owners(doctype: str, user: str | None = None) -> list[dict]:
	"""Whose records a team list can be narrowed to. A manager reaches every lead and deal in Frappe
	CRM, so they get every Sales Person who owns one, Sales One user or not (an owner with no Sales
	Person, such as office staff, is left out); the others get ``assignees``."""
	_require(doctype, "read")
	if not get(user).everything:
		return assignees(user)
	sales_people, sales_person, employee = _user_of_sales_person()
	table, person = frappe.qb.DocType(doctype), frappe.qb.DocType("User")
	owning = frappe.qb.from_(table).select(table[OWNER[doctype]]).distinct()
	return (
		sales_people.join(person)
		.on(person.name == employee.user_id)
		.select(person.name, person.full_name)
		.distinct()
		.where((sales_person.enabled == 1) & person.name.isin(owning))
		.orderby(person.full_name)
		.run(as_dict=True)
	)


def may_reassign(user: str | None = None) -> bool:
	"""Giving a record to someone else is for Regional Managers and above."""
	return bool(get(user).regional)


def _require(doctype: str, ptype: str):
	if doctype not in OWNER:
		frappe.throw(_("Sales One opens only leads and deals here, not {0}.").format(doctype))
	frappe.has_permission(doctype, ptype, throw=True)
