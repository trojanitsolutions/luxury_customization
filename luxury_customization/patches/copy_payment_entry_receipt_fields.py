import frappe
from frappe.utils import getdate

from luxury_customization.customizations import payment_entry

DOCTYPE = "Payment Entry"
FIELD_MAP = {
	"custom_receipt_date": "receipt_date",
	"custom_receipt_reference_number": "receipt_reference_number",
}


def execute():
	# Patches run before after_migrate, so make sure the target columns exist.
	payment_entry.create_custom_fields()

	for source, target in FIELD_MAP.items():
		if frappe.db.has_column(DOCTYPE, source):
			_copy(source, target)


def _copy(source, target):
	rows = frappe.db.sql(
		f"""select name, `{source}` as value from `tab{DOCTYPE}`
		where ifnull(`{source}`, '') != '' and ifnull(`{target}`, '') = ''""",
		as_dict=True,
	)
	for row in rows:
		value = _to_date(row.value) if target == "receipt_date" else row.value
		if value:
			frappe.db.set_value(DOCTYPE, row.name, target, value, update_modified=False)


def _to_date(value):
	# The old field may have been a Data field, so skip values that are not dates.
	try:
		return getdate(value)
	except Exception:
		return None
