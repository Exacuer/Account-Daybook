// Copyright (c) 2026, Daybook and contributors
// For license information, please see license.txt

// The server copies the BG's current values again on save (BankGuaranteeAction.set_bank_guarantee_details).
const CURRENT_BG_FIELDS = {
	bank_guarantee_number: "bank_guarantee_number",
	supplier: "supplier",
	purchase_order: "reference_docname",
	bg_amount: "amount",
	current_status: "bg_status",
	current_balance: "balance_amount",
	current_end_date: "end_date",
	current_claim_expiry_date: "claim_expiry_date",
};

frappe.ui.form.on("Bank Guarantee Action", {
	setup(frm) {
		frm.set_query("bank_guarantee", () => ({
			filters: { docstatus: 1, bg_status: ["!=", "Returned"] },
		}));
	},

	onload(frm) {
		if (frm.is_new() && frm.doc.bank_guarantee) frm.trigger("bank_guarantee");
	},

	bank_guarantee(frm) {
		if (!frm.doc.bank_guarantee) return;
		frappe.db
			.get_value("Bank Guarantee", frm.doc.bank_guarantee, [
				"reference_doctype",
				...Object.values(CURRENT_BG_FIELDS),
			])
			.then(({ message: bg }) => {
				for (const [fieldname, bg_fieldname] of Object.entries(CURRENT_BG_FIELDS)) {
					frm.set_value(fieldname, bg[bg_fieldname]);
				}
				if (bg.reference_doctype !== "Purchase Order") frm.set_value("purchase_order", null);
				frm.trigger("action_type");
			});
	},

	action_type(frm) {
		// Full balance by default; a smaller amount makes it a partial return.
		if (frm.doc.action_type === "Return" && !frm.doc.return_amount) {
			frm.set_value("return_amount", frm.doc.current_balance);
		}
		frm.trigger("return_amount");
	},

	return_amount(frm) {
		const returned = frm.doc.action_type === "Extend" ? 0 : flt(frm.doc.return_amount);
		frm.set_value("balance_after", flt(frm.doc.current_balance) - returned);
	},
});
