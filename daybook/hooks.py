app_name = "daybook"
app_title = "daybook"
app_publisher = "sanket"
app_description = "daybook"
app_email = "sanketkatkade782@gmail.com"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "daybook",
# 		"logo": "/assets/daybook/logo.png",
# 		"title": "daybook",
# 		"route": "/daybook",
# 		"has_permission": "daybook.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/daybook/css/daybook.css"
# app_include_js = "/assets/daybook/js/daybook.js"
app_include_js = [
	"/assets/daybook/report_column_settings.js",
	"/assets/daybook/financial_statement_export.js",
	"/assets/daybook/financial_report_template_filter.js",
]

# include js, css files in header of web template
# web_include_css = "/assets/daybook/css/daybook.css"
# web_include_js = "/assets/daybook/js/daybook.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "daybook/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
doctype_js = {
	"Purchase Order": "public/js/buying/purchase_order.js",
	"Bank Guarantee": "public/js/accounts/bank_guarantee.js",
}
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
doctype_tree_js = {"Account": "public/chart_of_accounts.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "daybook/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "daybook.utils.jinja_methods",
# 	"filters": "daybook.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "daybook.install.before_install"
# Custom fields / property setters for standard doctypes (see daybook/setup/install.py)
after_install = "daybook.setup.install.run"
after_migrate = "daybook.setup.install.run"

# Uninstallation
# ------------

# before_uninstall = "daybook.uninstall.before_uninstall"
# after_uninstall = "daybook.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "daybook.utils.before_app_install"
# after_app_install = "daybook.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "daybook.utils.before_app_uninstall"
# after_app_uninstall = "daybook.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "daybook.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# DocType Class
# ---------------
# Override standard doctype classes

override_doctype_class = {
	"Purchase Receipt": "daybook.buying.turnkey_ledger.TurnkeyPurchaseReceipt",
	"Purchase Invoice": "daybook.buying.turnkey_ledger.TurnkeyPurchaseInvoice",
}

# Document Events
# ---------------
# Hook on document methods and events

doc_events = {
	"Report": {
		"on_trash": "daybook.daybook.doctype.report_column_layout.report_column_layout.delete_layouts_of_report"
	},
	"User": {
		"on_trash": "daybook.daybook.doctype.report_column_layout.report_column_layout.delete_layouts_of_user"
	},
	"Purchase Order": {
		"validate": "daybook.buying.purchase_order.events.validate",
		"before_update_after_submit": "daybook.buying.purchase_order.events.before_update_after_submit",
	},
	"Project": {
		"validate": "daybook.projects.project.events.validate",
	},
	"Bank Guarantee": {
		"validate": "daybook.buying.purchase_order.bank_guarantee.validate",
		"on_submit": "daybook.buying.purchase_order.bank_guarantee.on_submit",
		"on_cancel": "daybook.buying.purchase_order.bank_guarantee.on_cancel",
	},
}

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"daybook.tasks.all"
# 	],
# 	"daily": [
# 		"daybook.tasks.daily"
# 	],
# 	"hourly": [
# 		"daybook.tasks.hourly"
# 	],
# 	"weekly": [
# 		"daybook.tasks.weekly"
# 	],
# 	"monthly": [
# 		"daybook.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "daybook.install.before_tests"

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "daybook.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "daybook.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
before_request = ["daybook.daybook.report_attachment.patch_query_report_run"]
# after_request = ["daybook.utils.after_request"]

# Job Events
# ----------
before_job = ["daybook.daybook.report_attachment.patch_query_report_run"]
# after_job = ["daybook.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"daybook.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

