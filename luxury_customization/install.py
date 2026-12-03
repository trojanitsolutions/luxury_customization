from luxury_customization.customizations import (
	company,
	employee,
	employee_checkin,
	purchase_invoice,
	purchase_order,
	purchase_receipt,
	rate_precision,
	supplier_quotation,
	item_price,
	uom_hierarchy,
	item_images,
	sales_invoice,
	payment_entry,
)
from luxury_customization.barcode import item_barcode

CUSTOM_FIELD_MODULES = [
	employee,
	company,
	employee_checkin,
	purchase_order,
	purchase_receipt,
	purchase_invoice,
	supplier_quotation,
	item_price,
	uom_hierarchy,
	item_images,
	sales_invoice,
	item_barcode,
	payment_entry,
]


def after_install():
	setup_customizations()


def after_migrate():
	setup_customizations()


def setup_customizations():
	for module in CUSTOM_FIELD_MODULES:
		module.create_custom_fields()
	rate_precision.set_rate_precision()
	sales_invoice.show_additional_discount_section()
