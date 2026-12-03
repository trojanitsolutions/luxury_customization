// Additional discount given while receiving a payment against one Sales Invoice.
// On submit the discount goes into the Sales Invoice's Additional Discount and lowers its
// Grand Total (customizations/invoice_discount.py). The server is the authority.

frappe.ui.form.on("Payment Entry", {
	setup(frm) {
		frm.set_query("payment_discount_account", () => ({
			filters: { company: frm.doc.company, is_group: 0 },
		}));
	},

	payment_discount_type(frm) {
		if (frm.doc.payment_discount_type === "Amount") {
			frm.set_value("payment_discount_percentage", 0);
		}
		luxury_payment_discount.apply_percentage(frm);
	},

	payment_discount_percentage(frm) {
		luxury_payment_discount.apply_percentage(frm);
	},

	payment_discount_amount(frm) {
		if (frm.__syncing_payment_discount) return;
		if (frm.doc.payment_discount_type === "Percentage") {
			luxury_payment_discount.sync(frm);
			return;
		}
		luxury_payment_discount.set_cash_after_discount(frm, flt(frm.doc.payment_discount_amount));
	},

	payment_discount_account(frm) {
		luxury_payment_discount.sync(frm);
	},

	received_amount(frm) {
		luxury_payment_discount.sync(frm);
	},
});

const luxury_payment_discount = {
	invoice_reference(frm) {
		const refs = frm.doc.references || [];
		if (refs.length === 1 && refs[0].reference_doctype === "Sales Invoice") return refs[0];
		return null;
	},

	async apply_percentage(frm) {
		if (frm.doc.payment_discount_type !== "Percentage") return;
		const ref = this.invoice_reference(frm);
		if (!ref) {
			frappe.msgprint(__("Additional Discount can only be given against exactly one Sales Invoice"));
			return;
		}
		const discount = flt(
			(flt(ref.outstanding_amount) * flt(frm.doc.payment_discount_percentage)) / 100,
			precision("payment_discount_amount")
		);
		await this.set_cash_after_discount(frm, discount);
	},

	// Default the cash to "outstanding - discount" so cash + discount settles the invoice.
	async set_cash_after_discount(frm, discount) {
		const ref = this.invoice_reference(frm);
		if (!ref) {
			if (discount) {
				frappe.msgprint(__("Additional Discount can only be given against exactly one Sales Invoice"));
			}
			return;
		}
		const outstanding = flt(ref.outstanding_amount);
		if (discount > outstanding) {
			frappe.msgprint(__("Discount cannot be more than the outstanding amount {0}", [outstanding]));
			return;
		}
		frm.__syncing_payment_discount = true;
		try {
			await frm.set_value("payment_discount_amount", discount);
			await frm.set_value("paid_amount", flt(outstanding - discount, precision("paid_amount")));
		} finally {
			frm.__syncing_payment_discount = false;
		}
		this.sync(frm);
	},

	sync(frm) {
		if (frm.__syncing_payment_discount) return;
		if (frm.doc.payment_type !== "Receive" || frm.doc.party_type !== "Customer") return;

		// Rows left by the older deduction-based version of this feature.
		if ((frm.doc.deductions || []).some((d) => d.is_payment_discount)) {
			frm.doc.deductions = frm.doc.deductions.filter((d) => !d.is_payment_discount);
			frm.doc.deductions.forEach((d, i) => (d.idx = i + 1));
			frm.refresh_field("deductions");
		}

		const ref = this.invoice_reference(frm);
		if (!flt(frm.doc.payment_discount_amount) || !ref) return;

		// The invoice's Grand Total is reduced by the discount on submit,
		// so the payment allocates only the cash received.
		frappe.model.set_value(ref.doctype, ref.name, "allocated_amount", flt(frm.doc.received_amount));
		frm.refresh_field("references");
		frm.events.set_total_allocated_amount(frm);
	},
};
