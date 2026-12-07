// Additional discount given while receiving a payment against one or more Sales Invoices.
// The header Discount Amount is split equally into each Sales Invoice row's Invoice Discount.
// The rows can be changed but must add up to the header total. On submit each row's discount goes
// into that Sales Invoice's Additional Discount (customizations/payment_entry.py). The server is
// the authority; this script only fills in values.

frappe.ui.form.on("Payment Entry", {
	setup(frm) {
		frm.set_query("payment_discount_account", () => ({
			filters: { company: frm.doc.company, is_group: 0 },
		}));
	},

	refresh(frm) {
		luxury_payment_discount.remember_invoices(frm);
		luxury_payment_discount.show_indicator(frm);
	},

	payment_discount_type(frm) {
		if (frm.doc.payment_discount_type === "Amount") {
			frm.set_value("payment_discount_percentage", 0);
		}
		luxury_payment_discount.split(frm);
	},

	payment_discount_percentage(frm) {
		luxury_payment_discount.split(frm);
	},

	payment_discount_amount(frm) {
		if (frm.__syncing_payment_discount) return;
		luxury_payment_discount.split(frm);
	},

	received_amount(frm) {
		luxury_payment_discount.sync(frm);
	},

	// Fires after "Get Outstanding Invoices" and other allocation changes.
	total_allocated_amount(frm) {
		if (frm.__syncing_payment_discount) return;
		if (luxury_payment_discount.invoices_changed(frm)) {
			luxury_payment_discount.split(frm);
		}
	},
});

frappe.ui.form.on("Payment Entry Reference", {
	invoice_discount(frm, cdt, cdn) {
		if (frm.__syncing_payment_discount) return;
		const row = locals[cdt][cdn];
		const outstanding = flt(row.outstanding_amount);
		if (flt(row.invoice_discount) > outstanding) {
			frappe.msgprint(
				__("Row {0}: Invoice Discount cannot be more than the outstanding amount {1}", [
					row.idx,
					outstanding,
				])
			);
			frappe.model.set_value(cdt, cdn, "invoice_discount", 0);
			return;
		}
		luxury_payment_discount.apply_allocations(frm);
	},

	references_remove(frm) {
		if (luxury_payment_discount.invoices_changed(frm)) {
			luxury_payment_discount.split(frm);
		}
	},
});

const luxury_payment_discount = {
	is_customer_receipt(frm) {
		return frm.doc.payment_type === "Receive" && frm.doc.party_type === "Customer";
	},

	invoice_rows(frm) {
		return (frm.doc.references || []).filter((d) => d.reference_doctype === "Sales Invoice");
	},

	invoice_key(frm) {
		return this.invoice_rows(frm)
			.map((d) => d.name)
			.join(",");
	},

	remember_invoices(frm) {
		frm.__payment_discount_invoices = this.invoice_key(frm);
	},

	invoices_changed(frm) {
		const changed = frm.__payment_discount_invoices !== this.invoice_key(frm);
		this.remember_invoices(frm);
		return changed && flt(frm.doc.payment_discount_amount) > 0;
	},

	// Same rule as _split_equally() on the server: an equal share per invoice, capped at its
	// outstanding amount; what a capped row cannot take is shared by the others.
	equal_shares(rows, total) {
		const shares = {};
		const precision_ = precision("payment_discount_amount");
		let remaining = total;
		let open_rows = rows.slice();
		while (open_rows.length) {
			const share = remaining / open_rows.length;
			const capped = open_rows.filter((d) => flt(d.outstanding_amount) < share);
			if (!capped.length) {
				open_rows.slice(0, -1).forEach((d) => {
					shares[d.name] = flt(share, precision_);
					remaining -= shares[d.name];
				});
				shares[open_rows[open_rows.length - 1].name] = flt(remaining, precision_);
				break;
			}
			capped.forEach((d) => {
				shares[d.name] = flt(d.outstanding_amount);
				remaining -= shares[d.name];
			});
			open_rows = open_rows.filter((d) => !capped.includes(d));
		}
		return shares;
	},

	async split(frm) {
		if (!this.is_customer_receipt(frm)) return;
		const rows = this.invoice_rows(frm);
		const outstanding = rows.reduce((sum, d) => sum + flt(d.outstanding_amount), 0);

		if (frm.doc.payment_discount_type === "Percentage") {
			const total = flt(
				(outstanding * flt(frm.doc.payment_discount_percentage)) / 100,
				precision("payment_discount_amount")
			);
			frm.__syncing_payment_discount = true;
			try {
				await frm.set_value("payment_discount_amount", total);
			} finally {
				frm.__syncing_payment_discount = false;
			}
		}

		const total = flt(frm.doc.payment_discount_amount);
		if (total && !rows.length) {
			frappe.msgprint(__("Additional Discount needs at least one Sales Invoice in References"));
			return;
		}
		if (total > outstanding + 0.005) {
			frappe.msgprint(
				__("Discount Amount {0} is more than the total outstanding {1} of the Sales Invoices", [
					total,
					outstanding,
				])
			);
			return;
		}

		const shares = total ? this.equal_shares(rows, total) : {};
		rows.forEach((d) => (d.invoice_discount = shares[d.name] || 0));
		await this.apply_allocations(frm);
	},

	// Discounted rows pay "outstanding - discount", so cash plus discount settles each invoice.
	// The paid amount becomes the total allocated. It is written directly: set_value would run
	// ERPNext's paid_amount handler, which reallocates the rows through an un-awaited server call.
	async apply_allocations(frm) {
		let paid = 0;
		(frm.doc.references || []).forEach((d) => {
			if (flt(d.invoice_discount)) {
				d.allocated_amount = flt(
					flt(d.outstanding_amount) - flt(d.invoice_discount),
					precision("allocated_amount")
				);
			}
			paid += flt(d.allocated_amount);
		});
		paid = flt(paid, precision("paid_amount"));

		frm.__syncing_payment_discount = true;
		try {
			frm.doc.paid_amount = frm.doc.received_amount = paid;
			frm.doc.base_paid_amount = flt(
				paid * flt(frm.doc.source_exchange_rate || 1),
				precision("base_paid_amount")
			);
			frm.doc.base_received_amount = flt(
				paid * flt(frm.doc.target_exchange_rate || 1),
				precision("base_received_amount")
			);
			["paid_amount", "received_amount", "base_paid_amount", "base_received_amount", "references"].forEach(
				(field) => frm.refresh_field(field)
			);
			frm.dirty();
			frm.events.set_total_allocated_amount(frm);
		} finally {
			frm.__syncing_payment_discount = false;
		}
		this.remember_invoices(frm);
		this.show_indicator(frm);
	},

	sync(frm) {
		if (frm.__syncing_payment_discount) return;
		if (!this.is_customer_receipt(frm)) return;

		// Rows left by the older deduction-based version of this feature.
		if ((frm.doc.deductions || []).some((d) => d.is_payment_discount)) {
			frm.doc.deductions = frm.doc.deductions.filter((d) => !d.is_payment_discount);
			frm.doc.deductions.forEach((d, i) => (d.idx = i + 1));
			frm.refresh_field("deductions");
		}

		// Cash plus discount cannot be more than what is outstanding on an invoice.
		let changed = false;
		(frm.doc.references || []).forEach((d) => {
			const max = flt(d.outstanding_amount) - flt(d.invoice_discount);
			if (flt(d.invoice_discount) && flt(d.allocated_amount) > max) {
				d.allocated_amount = flt(max, precision("allocated_amount"));
				changed = true;
			}
		});
		if (changed) {
			frm.refresh_field("references");
			frm.events.set_total_allocated_amount(frm);
		}
		this.show_indicator(frm);
	},

	show_indicator(frm) {
		frm.dashboard.clear_headline();
		const total = flt(frm.doc.payment_discount_amount);
		if (!total || frm.doc.docstatus !== 0) return;

		const rows_total = (frm.doc.references || []).reduce((sum, d) => sum + flt(d.invoice_discount), 0);
		const matches = Math.abs(rows_total - total) <= 0.005;
		frm.dashboard.set_headline_alert(
			__("Invoice Discount total {0} / Discount Amount {1}", [
				format_currency(rows_total, frm.doc.company_currency),
				format_currency(total, frm.doc.company_currency),
			]),
			matches ? "green" : "red"
		);
	},
};
