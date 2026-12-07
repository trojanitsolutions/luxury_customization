"""Additional discount given while receiving a payment against one or more Sales Invoices.

The header Discount Amount is the total discount. It is split equally across the Sales Invoice
rows in References into each row's Invoice Discount; the rows can be changed but must add up to
the total. On submit each row's discount is added to that Sales Invoice's Additional Discount
section, which lowers its Grand Total and reposts its ledger (see invoice_discount.py). The
payment then pays only the reduced amounts. Cancelling the payment takes the discounts off the
invoices again. Only the invoices' standard discount fields are used.
"""

import frappe
from frappe import _
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields as upsert_custom_fields
from frappe.utils import flt

from luxury_customization.customizations import invoice_discount

DISCOUNT_FLAG = "is_payment_discount"
APPLIES_TO = "eval:doc.payment_type=='Receive' && doc.party_type=='Customer'"
TOLERANCE = 0.005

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
			"description": "Percentage of the total outstanding of the Sales Invoices in References",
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
			"description": "Split equally across the Sales Invoices in References; "
			"the Invoice Discount column must add up to this amount",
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
	"Payment Entry Reference": [
		{
			"fieldname": "invoice_discount",
			"fieldtype": "Currency",
			"label": "Invoice Discount",
			"options": "Company:company:default_currency",
			"insert_after": "allocated_amount",
			"in_list_view": 1,
			"columns": 1,
			"depends_on": "eval:doc.reference_doctype=='Sales Invoice'",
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
	upsert_custom_fields(CUSTOM_FIELDS, update=True)
	for doctype in CUSTOM_FIELDS:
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

	if not _is_customer_receipt(doc):
		_clear_discount(doc)
		return

	if doc.payment_discount_type == "Percentage":
		_apply_percentage(doc)
	else:
		doc.payment_discount_percentage = 0

	total = flt(doc.payment_discount_amount, doc.precision("payment_discount_amount"))
	if total <= 0:
		_clear_discount(doc)
		return

	doc.payment_discount_amount = total
	_validate_currency(doc)
	if not doc.payment_discount_account:
		frappe.throw(_("Please set the Discount Account"))

	if not _discount_rows(doc):
		_split_equally(doc, total)
	_validate_rows(doc, total)


def before_submit(doc, method=None):
	"""Add each row's discount to its Sales Invoice's Additional Discount, then align the payment."""
	rows = _discount_rows(doc)
	if not rows or not _is_customer_receipt(doc):
		return

	adjustment = 0
	# Lock the invoices in name order, so two payments on the same invoices cannot deadlock.
	for row in sorted(rows, key=lambda d: d.reference_name):
		si = invoice_discount.apply(row.reference_name, flt(row.invoice_discount), doc.payment_discount_account)
		outstanding = flt(frappe.db.get_value("Sales Invoice", si.name, "outstanding_amount"))
		allocated = flt(row.allocated_amount)
		if abs(outstanding - allocated) < 1:
			# The invoice's rounded total can differ from the allocated amount by a fraction.
			adjustment += outstanding - allocated
			allocated = outstanding
		elif allocated > outstanding:
			frappe.throw(
				_(
					"After the discount, {0} has {1} outstanding, which is less than the Allocated Amount {2}. "
					"This happens when the invoice's discount is applied on Net Total with taxes."
				).format(si.name, outstanding, allocated)
			)

		row.allocated_amount = allocated
		row.total_amount = invoice_discount.receivable(si)
		row.outstanding_amount = outstanding

	doc.payment_discount_applied = 1
	received = flt(flt(doc.received_amount) + adjustment, doc.precision("received_amount"))
	doc.paid_amount = doc.received_amount = received
	doc.set_amounts()
	if flt(doc.difference_amount):
		frappe.throw(_("Difference Amount must be zero"))


def on_cancel(doc, method=None):
	if not doc.get("payment_discount_applied"):
		return

	rows = _discount_rows(doc)
	if rows:
		for row in sorted(rows, key=lambda d: d.reference_name):
			invoice_discount.revert(row.reference_name, flt(row.invoice_discount))
		return

	# Payments submitted before the Invoice Discount column existed hold only the header amount,
	# against a single Sales Invoice.
	total = flt(doc.payment_discount_amount)
	if total > 0:
		for d in _invoice_rows(doc):
			invoice_discount.revert(d.reference_name, total)


def _apply_percentage(doc):
	percentage = flt(doc.payment_discount_percentage)
	if not percentage:
		doc.payment_discount_amount = 0
		return
	if not 0 < percentage <= 100:
		frappe.throw(_("Discount Percentage must be between 0 and 100"))

	outstanding = sum(_latest_outstanding(row) for row in _required_invoice_rows(doc))
	doc.payment_discount_amount = flt(outstanding * percentage / 100, doc.precision("payment_discount_amount"))


def _split_equally(doc, total):
	"""Give each Sales Invoice row an equal share of the total, capped at its outstanding amount."""
	rows = _required_invoice_rows(doc)
	# Keyed by position: rows not saved yet have no name.
	outstanding = [_latest_outstanding(row) for row in rows]
	if total > sum(outstanding) + TOLERANCE:
		frappe.throw(
			_("Discount Amount {0} is more than the total outstanding {1} of the Sales Invoices").format(
				total, sum(outstanding)
			)
		)

	precision = doc.precision("payment_discount_amount")
	remaining = total
	open_rows = list(range(len(rows)))
	while open_rows:
		share = remaining / len(open_rows)
		capped = [i for i in open_rows if outstanding[i] < share]
		if not capped:
			for i in open_rows[:-1]:
				rows[i].invoice_discount = flt(share, precision)
				remaining -= rows[i].invoice_discount
			rows[open_rows[-1]].invoice_discount = flt(remaining, precision)
			return

		for i in capped:
			rows[i].invoice_discount = outstanding[i]
			remaining -= outstanding[i]
			open_rows.remove(i)


def _validate_rows(doc, total):
	references = doc.get("references") or []
	rows = _discount_rows(doc)

	rows_total = sum(flt(row.invoice_discount) for row in rows)
	if abs(rows_total - total) > TOLERANCE:
		frappe.throw(
			_("Invoice Discount total {0} in References must equal the Discount Amount {1}").format(
				flt(rows_total, doc.precision("payment_discount_amount")), total
			)
		)

	for row in rows:
		if row.reference_doctype != "Sales Invoice":
			frappe.throw(
				_("Row {0}: Invoice Discount can only be given on a Sales Invoice").format(row.idx)
			)

		if sum(1 for d in references if d.reference_name == row.reference_name) > 1:
			frappe.throw(
				_(
					"Row {0}: Invoice Discount cannot be given on {1} because it appears in more than one "
					"row (payment terms). Keep one row for this invoice."
				).format(row.idx, row.reference_name)
			)

		# ERPNext drops reference rows with nothing allocated, and the discount would go with them.
		if flt(row.allocated_amount) <= 0:
			frappe.throw(
				_(
					"Row {0}: {1} must have an Allocated Amount. The payment must pay part of every invoice "
					"it discounts, so lower its Invoice Discount below the outstanding amount."
				).format(row.idx, row.reference_name)
			)

		outstanding = _latest_outstanding(row)
		discount = flt(row.invoice_discount)
		if flt(row.allocated_amount) + discount > outstanding + TOLERANCE:
			frappe.throw(
				_(
					"Row {0}: Allocated Amount {1} plus Invoice Discount {2} is more than the outstanding "
					"amount {3} of {4}. Set Allocated Amount to {5} or less."
				).format(
					row.idx,
					flt(row.allocated_amount),
					discount,
					outstanding,
					row.reference_name,
					outstanding - discount,
				)
			)


def _is_customer_receipt(doc):
	return doc.payment_type == "Receive" and doc.party_type == "Customer"


def _invoice_rows(doc):
	return [d for d in doc.get("references") or [] if d.reference_doctype == "Sales Invoice"]


def _required_invoice_rows(doc):
	rows = _invoice_rows(doc)
	if not rows:
		frappe.throw(_("Additional Discount needs at least one Sales Invoice in References"))
	return rows


def _discount_rows(doc):
	return [d for d in doc.get("references") or [] if flt(d.get("invoice_discount")) > 0]


def _latest_outstanding(reference):
	if flt(reference.outstanding_amount):
		return flt(reference.outstanding_amount)
	return flt(frappe.db.get_value("Sales Invoice", reference.reference_name, "outstanding_amount"))


def _validate_currency(doc):
	company_currency = frappe.get_cached_value("Company", doc.company, "default_currency")
	if doc.paid_from_account_currency != company_currency or doc.paid_to_account_currency != company_currency:
		frappe.throw(_("Additional Discount is only supported when all accounts are in company currency"))


def _clear_discount(doc):
	doc.payment_discount_amount = 0
	doc.payment_discount_percentage = 0
	for row in doc.get("references") or []:
		row.invoice_discount = 0
