"""Additional discount given while receiving a payment against a Sales Invoice.

On submit the discount is added to the Sales Invoice's Additional Discount section, which
lowers its Grand Total and reposts its ledger (see invoice_discount.py). The payment then pays
only the reduced amount. Cancelling the payment takes the discount off the invoice again.
Only the invoice's standard discount fields are used.
"""

import frappe
from frappe import _
from frappe.custom.doctype.custom_field.custom_field import create_custom_field
from frappe.utils import flt

from luxury_customization.customizations import invoice_discount

DISCOUNT_FLAG = "is_payment_discount"
APPLIES_TO = "eval:doc.payment_type=='Receive' && doc.party_type=='Customer'"

CUSTOM_FIELDS = {
	"Payment Entry": [
		{
			"fieldname": "payment_discount_section",
			"fieldtype": "Section Break",
			"label": "Additional Discount",
			"insert_after": "base_received_amount_after_tax",
			"depends_on": APPLIES_TO,
			"collapsible": 1,
			"collapsible_depends_on": "eval:doc.payment_discount_amount",
		},
		{
			"fieldname": "payment_discount_type",
			"fieldtype": "Select",
			"label": "Discount Type",
			"options": "Amount\nPercentage",
			"default": "Amount",
			"insert_after": "payment_discount_section",
			"no_copy": 1,
		},
		{
			"fieldname": "payment_discount_percentage",
			"fieldtype": "Percent",
			"label": "Discount Percentage",
			"insert_after": "payment_discount_type",
			"depends_on": "eval:doc.payment_discount_type=='Percentage'",
			"description": "Percentage of the invoice outstanding amount",
			"no_copy": 1,
		},
		{
			"fieldname": "payment_discount_column",
			"fieldtype": "Column Break",
			"insert_after": "payment_discount_percentage",
		},
		{
			"fieldname": "payment_discount_amount",
			"fieldtype": "Currency",
			"label": "Discount Amount",
			"options": "Company:company:default_currency",
			"insert_after": "payment_discount_column",
			"read_only_depends_on": "eval:doc.payment_discount_type=='Percentage'",
			"no_copy": 1,
		},
		{
			"fieldname": "payment_discount_account",
			"fieldtype": "Link",
			"label": "Discount Account",
			"options": "Account",
			"insert_after": "payment_discount_amount",
			"mandatory_depends_on": "eval:doc.payment_discount_amount>0",
			"description": "Used as the invoice's Additional Discount Account when the invoice has no discount yet",
			"no_copy": 1,
		},
		{
			"fieldname": "payment_discount_applied",
			"fieldtype": "Check",
			"label": "Discount Applied to Invoice",
			"insert_after": "payment_discount_account",
			"read_only": 1,
			"hidden": 1,
			"no_copy": 1,
		},
	],
	"Payment Entry Deduction": [
		{
			"fieldname": DISCOUNT_FLAG,
			"fieldtype": "Check",
			"label": "Is Payment Discount",
			"insert_after": "is_exchange_gain_loss",
			"read_only": 1,
			"hidden": 1,
		},
	],
}


def create_custom_fields():
	for doctype, fields in CUSTOM_FIELDS.items():
		for field in fields:
			if not frappe.db.exists("Custom Field", {"dt": doctype, "fieldname": field["fieldname"]}):
				create_custom_field(doctype, field)
		frappe.clear_cache(doctype=doctype)


def delete_custom_fields():
	for doctype, fields in CUSTOM_FIELDS.items():
		for field in fields:
			name = frappe.db.get_value("Custom Field", {"dt": doctype, "fieldname": field["fieldname"]})
			if name:
				frappe.delete_doc("Custom Field", name, ignore_missing=True)
		frappe.clear_cache(doctype=doctype)


def before_validate(doc, method=None):
	# Rows from the older deduction-based version of this feature.
	for row in [d for d in doc.get("deductions") if d.get(DISCOUNT_FLAG)]:
		doc.remove(row)

	if not (doc.payment_type == "Receive" and doc.party_type == "Customer"):
		_clear_discount(doc)
		return

	if doc.payment_discount_type == "Percentage":
		if not flt(doc.payment_discount_percentage):
			doc.payment_discount_amount = 0
			return
		_apply_percentage(doc)
	else:
		doc.payment_discount_percentage = 0

	if flt(doc.payment_discount_amount) <= 0:
		doc.payment_discount_amount = 0
		return

	reference = _get_single_invoice_reference(doc)
	_validate_currency(doc)
	if not doc.payment_discount_account:
		frappe.throw(_("Please set the Discount Account"))

	discount = flt(doc.payment_discount_amount, doc.precision("payment_discount_amount"))
	outstanding = _latest_outstanding(reference)
	if flt(doc.received_amount) + discount > outstanding + 0.005:
		frappe.throw(
			_(
				"Paid Amount {0} plus Discount {1} is more than the outstanding amount {2} of {3}. "
				"Set Paid Amount to {4} or less."
			).format(
				flt(doc.received_amount), discount, outstanding, reference.reference_name, outstanding - discount
			)
		)

	# The invoice's Grand Total is reduced on submit, so the payment pays only the cash received.
	reference.allocated_amount = flt(doc.received_amount)


def before_submit(doc, method=None):
	"""Add the discount to the Sales Invoice's Additional Discount, then align the payment."""
	discount = flt(doc.payment_discount_amount)
	if discount <= 0 or not (doc.payment_type == "Receive" and doc.party_type == "Customer"):
		return

	reference = _get_single_invoice_reference(doc)
	si = invoice_discount.apply(reference.reference_name, discount, doc.payment_discount_account)
	doc.payment_discount_applied = 1

	outstanding = flt(frappe.db.get_value("Sales Invoice", si.name, "outstanding_amount"))
	received = flt(doc.received_amount)
	if abs(outstanding - received) < 1:
		# The invoice's rounded total can differ from the received amount by a fraction.
		received = outstanding
	elif received > outstanding:
		frappe.throw(
			_(
				"After the discount, {0} has {1} outstanding, which is less than the Received Amount {2}. "
				"This happens when the invoice's discount is applied on Net Total with taxes."
			).format(si.name, outstanding, received)
		)

	doc.paid_amount = doc.received_amount = received
	reference.allocated_amount = received
	reference.total_amount = invoice_discount.receivable(si)
	reference.outstanding_amount = outstanding
	doc.set_amounts()
	if flt(doc.difference_amount):
		frappe.throw(_("Difference Amount must be zero"))


def on_cancel(doc, method=None):
	if doc.get("payment_discount_applied") and flt(doc.payment_discount_amount) > 0:
		for d in doc.get("references"):
			if d.reference_doctype == "Sales Invoice":
				invoice_discount.revert(d.reference_name, flt(doc.payment_discount_amount))


def _apply_percentage(doc):
	percentage = flt(doc.payment_discount_percentage)
	if not 0 < percentage <= 100:
		frappe.throw(_("Discount Percentage must be between 0 and 100"))

	reference = _get_single_invoice_reference(doc)
	outstanding = _latest_outstanding(reference)
	discount = flt(outstanding * percentage / 100, doc.precision("payment_discount_amount"))
	doc.payment_discount_amount = discount
	doc.paid_amount = doc.received_amount = flt(outstanding - discount, doc.precision("paid_amount"))


def _latest_outstanding(reference):
	if flt(reference.outstanding_amount):
		return flt(reference.outstanding_amount)
	return flt(frappe.db.get_value("Sales Invoice", reference.reference_name, "outstanding_amount"))


def _get_single_invoice_reference(doc):
	references = doc.get("references") or []
	if len(references) != 1 or references[0].reference_doctype != "Sales Invoice":
		frappe.throw(_("Additional Discount can only be given when the payment is against exactly one Sales Invoice"))
	return references[0]


def _validate_currency(doc):
	company_currency = frappe.get_cached_value("Company", doc.company, "default_currency")
	if doc.paid_from_account_currency != company_currency or doc.paid_to_account_currency != company_currency:
		frappe.throw(_("Additional Discount is only supported when all accounts are in company currency"))


def _clear_discount(doc):
	doc.payment_discount_amount = 0
	doc.payment_discount_percentage = 0
