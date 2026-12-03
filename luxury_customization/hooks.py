app_name = "luxury_customization"
app_title = "luxury_customization"
app_publisher = "Trojan IT Solutions"
app_description = "Luxury Customization"
app_email = "dev3@trojanitsolutions.com"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "luxury_customization",
# 		"logo": "/assets/luxury_customization/logo.png",
# 		"title": "luxury_customization",
# 		"route": "/luxury_customization",
# 		"has_permission": "luxury_customization.api.permission.has_app_permission"
# 	}
# ]
after_install = "luxury_customization.install.after_install"
after_migrate = "luxury_customization.install.after_migrate"
after_uninstall = "luxury_customization.uninstall.after_uninstall"
# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/luxury_customization/css/luxury_customization.css"
app_include_js = ["/assets/luxury_customization/js/barcode/barcode_multi_item.js"]

# include js, css files in header of web template
# web_include_css = "/assets/luxury_customization/css/luxury_customization.css"
# web_include_js = "/assets/luxury_customization/js/luxury_customization.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "luxury_customization/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
doctype_js = {
	"Company": "public/js/company.js",
	"Purchase Order": ["public/js/uom_hierarchy.js", "public/js/purchase_order.js"],
	"Purchase Receipt": ["public/js/uom_hierarchy.js", "public/js/purchase_receipt.js"],
	"Purchase Invoice": ["public/js/uom_hierarchy.js", "public/js/purchase_invoice.js", "public/js/item_images.js"],
	"Supplier Quotation": ["public/js/uom_hierarchy.js", "public/js/supplier_quotation.js"],
	"Material Request": "public/js/material_request.js",
	"Payment Entry": "public/js/payment_entry.js",
}

fixtures = [
    {
        "dt": "Inventory Dimension"
    }
]
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "luxury_customization/public/icons.svg"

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
# 	"methods": "luxury_customization.utils.jinja_methods",
# 	"filters": "luxury_customization.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "luxury_customization.install.before_install"
# after_install = "luxury_customization.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "luxury_customization.uninstall.before_uninstall"
# after_uninstall = "luxury_customization.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "luxury_customization.utils.before_app_install"
# after_app_install = "luxury_customization.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "luxury_customization.utils.before_app_uninstall"
# after_app_uninstall = "luxury_customization.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "luxury_customization.build.after_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "luxury_customization.notifications.get_notification_config"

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

doc_events = {
	"Purchase Order": {
		"before_validate": "luxury_customization.customizations.purchase_order.before_validate",
		"validate": "luxury_customization.customizations.purchase_order.validate",
		"before_update_after_submit": "luxury_customization.customizations.purchase_order.validate",
		"on_submit": [
			"luxury_customization.customizations.selling_price.on_submit",
			"luxury_customization.customizations.uom_hierarchy.on_submit",
		],
	},
	"Purchase Receipt": {
		"before_validate": "luxury_customization.customizations.purchase_receipt.before_validate",
		"validate": "luxury_customization.customizations.purchase_receipt.validate",
		"before_update_after_submit": "luxury_customization.customizations.purchase_receipt.validate",
		"on_submit": [
			"luxury_customization.customizations.selling_price.on_submit",
			"luxury_customization.customizations.uom_hierarchy.on_submit",
		],
	},
	"Purchase Invoice": {
		"before_validate": "luxury_customization.customizations.purchase_invoice.before_validate",
		"validate": "luxury_customization.customizations.purchase_invoice.validate",
		"before_update_after_submit": "luxury_customization.customizations.purchase_invoice.validate",
		"on_submit": [
			"luxury_customization.customizations.selling_price.on_submit",
			"luxury_customization.customizations.uom_hierarchy.on_submit",
		],
	},
	"Supplier Quotation": {
		"before_validate": "luxury_customization.customizations.supplier_quotation.before_validate",
		"validate": "luxury_customization.customizations.supplier_quotation.validate",
		"before_update_after_submit": "luxury_customization.customizations.supplier_quotation.validate",
		"on_submit": "luxury_customization.customizations.uom_hierarchy.on_submit",
	},
	"Accounts Settings": {
		"on_update": "luxury_customization.customizations.sales_invoice.show_additional_discount_section",
	},
	"Payment Entry": {
		"before_validate": "luxury_customization.customizations.payment_entry.before_validate",
		"before_submit": "luxury_customization.customizations.payment_entry.before_submit",
		"on_cancel": "luxury_customization.customizations.payment_entry.on_cancel",
	},
	"Employee Checkin": {
		"before_insert": "luxury_customization.customizations.employee_checkin.set_check_in_time",
		"on_update": "luxury_customization.customizations.employee_checkin.make_employee_image_public"
	},
	"File": {
		"before_insert": "luxury_customization.customizations.employee_checkin.link_employee_checkin_image_field"
	}
}

# Scheduled Tasks
# ---------------

scheduler_events = {
	"daily": [
		"luxury_customization.tasks.send_company_document_expiry_notifications"
	],
}

# Testing
# -------

# before_tests = "luxury_customization.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "luxury_customization.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
override_whitelisted_methods = {
	"frappe.website.doctype.web_form.web_form.accept": "luxury_customization.customizations.employee_checkin.accept",
	"erpnext.stock.utils.scan_barcode": "luxury_customization.barcode.api.scan_barcode",
}

override_doctype_class = {
	"Item": "luxury_customization.barcode.item.CustomItem",
}
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "luxury_customization.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["luxury_customization.utils.before_request"]
# after_request = ["luxury_customization.utils.after_request"]

# Job Events
# ----------
# before_job = ["luxury_customization.utils.before_job"]
# after_job = ["luxury_customization.utils.after_job"]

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
# 	"luxury_customization.auth.validate"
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

