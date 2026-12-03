import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_field

def create_custom_fields():
    custom_fields = {
        "Sales Invoice": [
            {
                "fieldname": "old_invoice_number",
                "fieldtype": "Data",
                "label": "Old Invoice Number",
                "insert_after": "customer",
                "reqd": 0,
                "in_standard_filter": 1,
            }
        ]
    }

    for doctype, fields in custom_fields.items(): 
        for field in fields: 
            if not frappe.db.exists("Custom Field", {"dt": doctype, "fieldname": field["fieldname"]}):
                create_custom_field(doctype, field) 
                frappe.db.commit() 
                frappe.clear_cache(doctype=doctype)

def delete_custom_fields(): 
    custom_fields_to_delete = { "Sales Invoice": ["old_invoice_number", "payment_discount_amount"] }  

    for doctype, fields in custom_fields_to_delete.items(): 
        for field_name in fields: 
            if frappe.db.exists("Custom Field", {"dt": doctype, "fieldname": field_name}): 
                frappe.delete_doc("Custom Field", f"{doctype}-{field_name}", ignore_missing=True) 
                frappe.db.commit() 
                frappe.clear_cache(doctype=doctype)      

# The Additional Discount section holds the discount given while receiving payment
# (see payment_entry.py). Accounts Settings > "Enable Discounts and Margin" hides it on all
# selling and buying documents; keep it visible on Sales Invoice only.
ALWAYS_VISIBLE_FIELDS = ("additional_discount_section", "additional_discount_account")


def show_additional_discount_section(doc=None, method=None):
    from frappe.custom.doctype.property_setter.property_setter import make_property_setter

    for fieldname in ALWAYS_VISIBLE_FIELDS:
        make_property_setter(
            "Sales Invoice", fieldname, "hidden", 0, "Check", validate_fields_for_doctype=False
        )
    frappe.clear_cache(doctype="Sales Invoice")
