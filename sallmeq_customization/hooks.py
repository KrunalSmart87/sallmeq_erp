app_name = "sallmeq_customization"
app_title = "Sallmeq ERP"
app_publisher = "Krunal Smart"
app_description = "ERP for Sallmeq"
app_email = "krunalsmart87@gmail.com"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "sallmeq_customization",
# 		"logo": "/assets/sallmeq_customization/logo.png",
# 		"title": "Sallmeq ERP",
# 		"route": "/sallmeq_customization",
# 		"has_permission": "sallmeq_customization.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/sallmeq_customization/css/sallmeq_customization.css"
# app_include_js = "/assets/sallmeq_customization/js/sallmeq_customization.js"

# include js, css files in header of web template
# web_include_css = "/assets/sallmeq_customization/css/sallmeq_customization.css"
# web_include_js = "/assets/sallmeq_customization/js/sallmeq_customization.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "sallmeq_customization/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# --- Item / Quotation ---
# --- Quote Builder ---
doctype_js = {
	"Item": "public/js/item.js",
	"Quotation": "customizations/quotation/quotation.js",
}

doc_events = {
	"Item": {
		"validate": "sallmeq_customization.customizations.item.item.validate",
		"on_update": "sallmeq_customization.customizations.item.item.on_update",
	},
	"Quotation": {
		"before_insert": "sallmeq_customization.customizations.quotation.quotation.set_default_quote_template",
		"validate": "sallmeq_customization.customizations.quotation.quotation.validate",
	},
}

after_migrate = "sallmeq_customization.setup.install.after_migrate"

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "sallmeq_customization/public/icons.svg"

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

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "sallmeq_customization.utils.jinja_methods",
# 	"filters": "sallmeq_customization.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "sallmeq_customization.install.before_install"
# after_install = "sallmeq_customization.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "sallmeq_customization.uninstall.before_uninstall"
# after_uninstall = "sallmeq_customization.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "sallmeq_customization.utils.before_app_install"
# after_app_install = "sallmeq_customization.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "sallmeq_customization.utils.before_app_uninstall"
# after_app_uninstall = "sallmeq_customization.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "sallmeq_customization.build.after_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "sallmeq_customization.notifications.get_notification_config"

# Awesome Bar
# -----------
# Extra search results: list of dicts with label, description, route, index.
# route: ["List", "ToDo"], "/desk/docs/some/page", or "https://example.com"
# awesomebar_search = ["sallmeq_customization.search.awesomebar_results"]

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

# Document Events
# ---------------
# Hook on document methods and events

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"sallmeq_customization.tasks.all"
# 	],
# 	"daily": [
# 		"sallmeq_customization.tasks.daily"
# 	],
# 	"hourly": [
# 		"sallmeq_customization.tasks.hourly"
# 	],
# 	"weekly": [
# 		"sallmeq_customization.tasks.weekly"
# 	],
# 	"monthly": [
# 		"sallmeq_customization.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "sallmeq_customization.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "sallmeq_customization.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "sallmeq_customization.event.get_events"
# }
override_whitelisted_methods = {
	"frappe.utils.print_format.download_pdf":
		"sallmeq_customization.customizations.quotation.api.download_sales_order_pdf",
}
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "sallmeq_customization.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["sallmeq_customization.utils.before_request"]
# after_request = ["sallmeq_customization.utils.after_request"]

# Job Events
# ----------
# before_job = ["sallmeq_customization.utils.before_job"]
# after_job = ["sallmeq_customization.utils.after_job"]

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
# 	"sallmeq_customization.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

