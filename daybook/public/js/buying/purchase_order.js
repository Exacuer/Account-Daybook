// Purchase Order form:
// - live PO Type: the user selects Item Type on each item row; this recalculates the header.
// - Plant / Site: only the ones added to the selected Project can be chosen.
// The server (daybook.buying.purchase_order.events) is the final authority on save.

// Keep in sync with daybook/buying/purchase_order/po_type.py -> determine_po_type
function get_po_type(items) {
	const types = new Set((items || []).map((row) => row.po_type).filter(Boolean));
	const has_capex = types.has("CAPEX");
	const has_opex = types.has("OPEX");

	if (has_capex && has_opex) return "General";
	if (has_capex) return "CAPEX";
	if (has_opex) return "OPEX";
	if (types.has("Turnkey")) return "Turnkey";
	return "";
}

function refresh_po_type(frm) {
	if (frm.doc.docstatus !== 0) return;
	const po_type = get_po_type(frm.doc.items);
	if ((frm.doc.po_type || "") !== po_type) {
		frm.set_value("po_type", po_type);
	}
}

frappe.ui.form.on("Purchase Order Item", {
	po_type: refresh_po_type,
	items_remove: refresh_po_type,
});

// Plant / Site: limited to the selected Project's Plants / Sites tables
// (search: daybook.projects.project.queries).
const PROJECT_LINK_FIELDS = {
	plant: "daybook.projects.project.queries.plant_query",
	site: "daybook.projects.project.queries.site_query",
};

frappe.ui.form.on("Purchase Order", {
	setup(frm) {
		setup_annexure(frm);
		for (const [fieldname, query] of Object.entries(PROJECT_LINK_FIELDS)) {
			frm.set_query(fieldname, () => {
				if (!frm.doc.project) {
					frappe.throw(__("Please select a Project first."));
				}
				return { query, filters: { project: frm.doc.project } };
			});
		}
	},

	refresh(frm) {
		add_annexure_buttons(frm);

		// Create -> Bank Guarantee: opens a new Bank Guarantee pre-filled from this PO.
		// Once submitted, it shows up in this PO's "Bank Guarantee" tab.
		if (frm.doc.docstatus === 1 && !["Closed", "Delivered"].includes(frm.doc.status)) {
			frm.add_custom_button(
				__("Bank Guarantee"),
				() =>
					frappe.model.open_mapped_doc({
						method: "daybook.buying.purchase_order.bank_guarantee.make_bank_guarantee",
						frm,
					}),
				__("Create")
			);
		}
	},

	project(frm) {
		// Plant / Site chosen for the previous project may not belong to the new one.
		for (const fieldname of Object.keys(PROJECT_LINK_FIELDS)) {
			if (frm.doc[fieldname]) frm.set_value(fieldname, null);
		}
	},
});

// Bank Guarantee tab: Supplier / Purchase Order on each row come from the PO
// (the server sets them again on save).
frappe.ui.form.on("Purchase Order Bank Guarantee", {
	bank_guarantees_add(frm, cdt, cdn) {
		frappe.model.set_value(cdt, cdn, "supplier", frm.doc.supplier);
		if (!frm.is_new()) frappe.model.set_value(cdt, cdn, "purchase_order", frm.doc.name);
	},
});

// Annexure-A (Terms tab): Heading -> Template (Terms and Conditions of that heading)
// -> Details loaded from the template and editable for this PO.
// Server side: daybook.buying.purchase_order.annexure.
function setup_annexure(frm) {
	frm.set_query("terms_template", "annexure_clauses", (doc, cdt, cdn) => {
		const row = locals[cdt][cdn];
		if (!row.clause_heading) {
			frappe.throw(__("Please select a Heading first."));
		}
		return { filters: { clause_heading: row.clause_heading, disabled: 0, buying: 1 } };
	});
}

function add_annexure_buttons(frm) {
	const grid = frm.fields_dict.annexure_clauses?.grid;
	if (!grid) return;
	// The grid keeps its buttons across refreshes: add once, then show only on drafts.
	const $btn = grid.add_custom_button(__("Get Default Clauses"), () => get_default_clauses(frm));
	$btn.toggleClass("hidden", frm.doc.docstatus !== 0);
}

function get_default_clauses(frm) {
	frappe.call({
		method: "daybook.buying.purchase_order.annexure.get_default_clauses",
		freeze: true,
		callback: ({ message }) => {
			const { headings, clauses } = message;
			if (!clauses.length) {
				frappe.msgprint(
					__(
						"No default clauses found. In Terms and Conditions, set a Clause Heading and tick Include by Default in PO Annexure."
					)
				);
				return;
			}
			// Headings already in the table are kept as the user edited them.
			const existing = new Set((frm.doc.annexure_clauses || []).map((r) => r.clause_heading));
			const to_add = clauses.filter((c) => !existing.has(c.clause_heading));
			for (const clause of to_add) {
				frm.add_child("annexure_clauses", clause);
			}
			sort_annexure(frm, headings);
			frm.refresh_field("annexure_clauses");
			frappe.show_alert({
				message: to_add.length
					? __("{0} clause(s) added.", [to_add.length])
					: __("All default clauses are already in the table."),
				indicator: to_add.length ? "green" : "blue",
			});
		},
	});
}

// Annexure-A print order: the order of the headings (stable within a heading).
function sort_annexure(frm, headings) {
	const position = (h) => {
		const i = headings.indexOf(h);
		return i === -1 ? headings.length : i;
	};
	frm.doc.annexure_clauses.sort(
		(a, b) => position(a.clause_heading) - position(b.clause_heading) || a.idx - b.idx
	);
	frm.doc.annexure_clauses.forEach((row, i) => (row.idx = i + 1));
}

frappe.ui.form.on("Purchase Order Annexure Clause", {
	clause_heading(frm, cdt, cdn) {
		// A template of the previous heading no longer applies.
		const row = locals[cdt][cdn];
		if (row.terms_template) frappe.model.set_value(cdt, cdn, "terms_template", null);
	},

	terms_template(frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		if (!row.terms_template) return;
		frappe.db.get_value("Terms and Conditions", row.terms_template, "terms").then(({ message }) => {
			frappe.model.set_value(cdt, cdn, "details", message?.terms || "");
		});
	},
});
