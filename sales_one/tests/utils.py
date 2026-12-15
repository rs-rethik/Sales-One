import frappe


def make_user(email: str, *roles: str) -> str:
	if not frappe.db.exists("User", email):
		frappe.get_doc(
			{"doctype": "User", "email": email, "first_name": email.split("@")[0], "send_welcome_email": 0}
		).insert(ignore_permissions=True)
	frappe.get_doc("User", email).add_roles(*roles)
	return email


def make_customer(name: str) -> str:
	if not frappe.db.exists("Customer", name):
		frappe.get_doc(
			{
				"doctype": "Customer",
				"customer_name": name,
				"customer_group": frappe.db.get_value("Customer Group", {"is_group": 0}),
				"territory": frappe.db.get_value("Territory", {"is_group": 0}),
			}
		).insert(ignore_permissions=True)
	return name


def make_deal(owner: str, organization: str, status: str = "Qualification", value: float = 100000) -> str:
	lost = {"lost_reason": "Poor Fit"} if status == "Lost" else {}
	if not frappe.db.exists("CRM Organization", organization):
		frappe.get_doc({"doctype": "CRM Organization", "organization_name": organization}).insert(
			ignore_permissions=True
		)
	deal = frappe.get_doc(
		{
			"doctype": "CRM Deal",
			"organization": organization,
			"deal_owner": owner,
			"status": status,
			"deal_value": value,
			**lost,
		}
	).insert(ignore_permissions=True)
	return deal.name
