// Actions -> Extend / Return: opens a Bank Guarantee Action for approval
// (daybook/daybook/doctype/bank_guarantee_action). Approval applies it to this BG.
const BG_STATUS_INDICATORS = {
	Active: "green",
	Extended: "blue",
	"Partially Returned": "orange",
	"Partially Returned & Extended": "purple",
	Returned: "gray",
};

frappe.ui.form.on("Bank Guarantee", {
	refresh(frm) {
		if (frm.doc.docstatus !== 1) return;
		const status = frm.doc.bg_status || "Active";
		frm.page.set_indicator(__(status), BG_STATUS_INDICATORS[status]);
		if (status === "Returned") return;

		for (const action_type of ["Extend", "Return"]) {
			frm.add_custom_button(
				__(action_type),
				() => frappe.new_doc("Bank Guarantee Action", { bank_guarantee: frm.doc.name, action_type }),
				__("Actions"),
			);
		}
	},
});
