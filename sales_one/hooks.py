app_name = "sales_one"
app_title = "Sales One"
app_publisher = "Aerele Technologies"
app_description = "Everything a sales person needs, without Desk"
app_email = "rethik@aerele.in"
app_license = "mit"

# Territory, Employee and Sales Person come from ERPNext.
required_apps = ["erpnext"]

after_install = ["sales_one.role_permissions.apply", "sales_one.mail_threads.ensure_thread_field"]
# email in Chat: the thread field on Communication and its indexes (sales_one/mail_threads.py)
after_migrate = ["sales_one.mail_threads.ensure_thread_field"]

add_to_apps_screen = [
	{
		"name": "sales_one",
		"logo": "/assets/sales_one/images/logo.svg",
		"title": "Sales One",
		"route": "/sales",
		"has_permission": "sales_one.access.has_app_permission",
	}
]

# The app (frontend/, built into www/sales.html) serves every path under /sales.
website_route_rules = [
	{"from_route": "/sales/sw.js", "to_route": "sales_sw"},
	{"from_route": "/sales/<path:app_path>", "to_route": "sales"},
]

# the installable app's service worker, served inside /sales/ (pwa.py)
page_renderer = ["sales_one.pwa.ServiceWorkerRenderer"]

fixtures = [
	{
		"dt": "Role",
		"filters": [["name", "in", ["Sales One User", "Sales One Regional Manager", "Sales One Manager"]]],
	},
	# a lead's GSTIN (gstin.py). No module on purpose: uninstalling the app must not drop its data.
	# and the exhibition or event where a lead was met (create.py), and the GPS position and IP
	# address a lead was made from (lead_origin.py)
	{
		"dt": "Custom Field",
		"filters": [
			[
				"name",
				"in",
				[
					"CRM Lead-custom_gstin",
					"CRM Lead-custom_event_name",
					"CRM Lead-custom_created_latitude",
					"CRM Lead-custom_created_longitude",
					"CRM Lead-custom_created_accuracy",
					"CRM Lead-custom_created_ip",
				],
			]
		],
	},
]

# A user's reach in Sales One comes from these records (sales_one/scope.py): when one changes, the
# cached scopes are dropped. One cache call per save.
doc_events = {
	"Sales Person": {"on_update": "sales_one.scope.clear", "on_trash": "sales_one.scope.clear"},
	"CRM Territory": {"on_update": "sales_one.scope.clear", "on_trash": "sales_one.scope.clear"},
	"Employee": {"on_update": "sales_one.scope.clear", "on_trash": "sales_one.scope.clear"},
	"User": {
		"on_update": ["sales_one.scope.clear", "sales_one.push.on_user_update"],
		"on_trash": "sales_one.passkey.on_user_trash",
	},
	# notifications: each of these only queues a job (sales_one/notify.py)
	"CRM Lead": {
		"on_update": "sales_one.notify.on_record_update",
		# a lead from a Meta ad gets a welcome email (sales_one/meta_lead_email.py)
		"after_insert": "sales_one.meta_lead_email.on_lead_insert",
	},
	"CRM Deal": {
		"on_update": "sales_one.notify.on_record_update",
		# a deal made from a lead takes over the lead's open follow-ups (sales_one/follow_ups.py)
		"after_insert": "sales_one.follow_ups.move_from_lead",
	},
	"ToDo": {"after_insert": "sales_one.notify.on_todo"},
	"Periskope Message": {"after_insert": "sales_one.notify.on_message"},
	# a new email gets its thread, and the mailbox's users a live update (sales_one/mail_threads.py)
	"Communication": {"after_insert": "sales_one.mail_threads.on_communication_insert"},
}

# the Stock page's search log is kept for half a year (Log Settings can change it)
default_log_clearing_doctypes = {"Sales One Stock Search": 180}

scheduler_events = {
	"daily": ["sales_one.notify.delete_old", "sales_one.stock_alerts.delete_old"],
	# keeps the Stock page's in-stock order ready (stock.STOCK_ORDER_TTL)
	"cron": {
		"*/5 * * * *": ["sales_one.stock.refresh_stock_order"],
		# Notify me when back in stock (sales_one/stock_alerts.py)
		"*/15 * * * *": ["sales_one.stock_alerts.check"],
	},
}
