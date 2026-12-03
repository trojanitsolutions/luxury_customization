"""Add or remove a payment-time discount in a submitted Sales Invoice's Additional Discount section.

The discount is added to `discount_amount`, so Grand Total goes down. Then the invoice's ledger
entries are reposted the same way ERPNext's Repost Accounting Ledger does it (reverse the old
entries, post new ones).

- Invoice with no Additional Discount yet: the discount is set as a cash discount on Grand
  Total with the payment's Discount Account, so item rates and taxes stay as they are and the
  discount account is debited.
- Invoice that already has an Additional Discount: its settings (Apply On, account) are kept
  and the payment discount is added to the amount.
"""

import frappe
from frappe import _
from frappe.utils import flt


def apply(invoice, discount, account):
	si = _lock(invoice)
	if si.is_return or si.is_pos:
		frappe.throw(_("Additional Discount cannot be given on a POS or return invoice {0}").format(si.name))

	if not flt(si.discount_amount):
		si.apply_discount_on = "Grand Total"
		si.is_cash_or_non_trade_discount = 1
		si.additional_discount_account = account

	si.additional_discount_percentage = 0
	si.discount_amount = flt(si.discount_amount) + flt(discount)
	_recalculate_and_repost(si)
	return si


def revert(invoice, discount):
	si = _lock(invoice)
	si.additional_discount_percentage = 0
	si.discount_amount = max(flt(si.discount_amount) - flt(discount), 0)
	if not si.discount_amount and si.is_cash_or_non_trade_discount:
		si.is_cash_or_non_trade_discount = 0
		si.additional_discount_account = None
	_recalculate_and_repost(si)
	return si


def receivable(si):
	if not si.disable_rounded_total and flt(si.rounded_total):
		return flt(si.rounded_total)
	return flt(si.grand_total)


def _lock(invoice):
	si = frappe.get_doc("Sales Invoice", invoice, for_update=True)
	if si.docstatus != 1:
		frappe.throw(_("Sales Invoice {0} must be submitted").format(invoice))
	return si


def _recalculate_and_repost(si):
	old_receivable = receivable(si)

	si.calculate_taxes_and_totals()
	si.set_total_in_words()
	_rescale_payment_schedule(si, old_receivable)

	si.db_update()
	for table in ("items", "taxes", "payment_schedule"):
		for row in si.get(table):
			row.db_update()

	_repost_ledger(si)
	si.reload()
	si.set_status(update=True)
	si.notify_update()


def _rescale_payment_schedule(si, old_receivable):
	rows = si.get("payment_schedule") or []
	if not rows or not old_receivable:
		return

	new_receivable = receivable(si)
	ratio = new_receivable / old_receivable
	remaining = new_receivable
	for i, row in enumerate(rows):
		precision = row.precision("payment_amount")
		amount = remaining if i == len(rows) - 1 else flt(flt(row.payment_amount) * ratio, precision)
		remaining -= amount
		row.payment_amount = amount
		row.base_payment_amount = flt(amount * flt(si.conversion_rate), precision)
		row.outstanding = flt(amount - flt(row.paid_amount) - flt(row.discounted_amount), precision)
		row.base_outstanding = flt(row.outstanding * flt(si.conversion_rate), precision)


def _repost_ledger(si):
	from erpnext.accounts.doctype.repost_accounting_ledger.repost_accounting_ledger import _repost_invoices

	_repost_invoices(si, delete_cancelled_entries=False)
