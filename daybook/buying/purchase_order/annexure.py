"""Annexure-A (Terms and Conditions of the Service Order) on the Purchase Order.

Masters: standard "Terms and Conditions" records, one per clause variant, tagged with a
Clause Heading (custom field, see setup/custom_fields/terms_and_conditions.py), e.g.
    "Payment - 30/50/20"   -> Terms of Payment
    "Arbitration - Hyd"    -> Arbitration   (+ "Include by Default in PO Annexure")

On the PO (Terms tab -> Annexure-A table, child doctype "Purchase Order Annexure Clause")
the user picks Heading -> Template, and the template's text is loaded into Details, which
stays editable for this PO only. The PO's print format prints the table (Heading | Details).
"""

import frappe
from frappe import _

# Print / sort order of the Annexure-A clauses. Used as the Select options of
# "Terms and Conditions".clause_heading and "Purchase Order Annexure Clause".clause_heading:
# when adding a heading, update both this list and purchase_order_annexure_clause.json
# (test_annexure checks they match).
ANNEXURE_HEADINGS = (
	"Scope of Work",
	"Work Completion Period",
	"Terms of Payment",
	"Price Basis",
	"Taxes & Duties",
	"With-holding Tax",
	"Liquidated Damages for Delay in Services Rendered",
	"Force Majeure",
	"Observance of Secrecy",
	"Limitation of Liability",
	"Indemnification",
	"Arbitration",
	"Consequential Losses",
	"Termination",
	"Order Acceptance",
	"Governing Law and Jurisdiction",
	"General",
)


def heading_sort_key(heading):
	"""Position of a heading in ANNEXURE_HEADINGS; unknown headings go last."""
	try:
		return ANNEXURE_HEADINGS.index(heading)
	except ValueError:
		return len(ANNEXURE_HEADINGS)


def validate_annexure(doc):
	"""Check every Annexure-A row of a Purchase Order and fill blank Details from the template."""
	rows = doc.get("annexure_clauses") or []
	templates = {row.terms_template for row in rows if row.terms_template}
	template_data = {}
	if templates:
		template_data = {
			d.name: d
			for d in frappe.db.get_all(
				"Terms and Conditions",
				filters={"name": ("in", list(templates))},
				fields=["name", "clause_heading", "terms"],
			)
		}

	for row in rows:
		if row.terms_template:
			template = template_data.get(row.terms_template)
			if template and template.clause_heading and template.clause_heading != row.clause_heading:
				frappe.throw(
					_("Annexure-A Row #{0}: Template {1} is for {2}, not {3}.").format(
						row.idx,
						frappe.bold(row.terms_template),
						frappe.bold(_(template.clause_heading)),
						frappe.bold(_(row.clause_heading)),
					),
					title=_("Wrong Template"),
				)
			if template and is_blank_html(row.details):
				row.details = template.terms

		if is_blank_html(row.details):
			frappe.throw(
				_("Annexure-A Row #{0}: Details are required for {1}.").format(
					row.idx, frappe.bold(_(row.clause_heading))
				),
				title=_("Missing Details"),
			)


def is_blank_html(value):
	"""True for empty Text Editor values such as '' or '<div><p><br></p></div>' or '<p>&nbsp;</p>'."""
	from html import unescape

	from frappe.utils import strip_html

	return not unescape(strip_html(value or "")).replace("\u00a0", " ").strip()


@frappe.whitelist()
def get_default_clauses():
	"""Clause templates marked "Include by Default in PO Annexure", in Annexure-A order.

	Used by the "Get Default Clauses" button on the PO's Annexure-A table.
	"""
	frappe.has_permission("Purchase Order", "write", throw=True)
	templates = frappe.db.get_all(
		"Terms and Conditions",
		filters={"disabled": 0, "buying": 1, "annexure_default": 1, "clause_heading": ("is", "set")},
		fields=["name", "clause_heading", "terms"],
		order_by="title asc",
	)
	templates.sort(key=lambda d: heading_sort_key(d.clause_heading))
	return {
		"headings": list(ANNEXURE_HEADINGS),
		"clauses": [
			{"clause_heading": d.clause_heading, "terms_template": d.name, "details": d.terms}
			for d in templates
		],
	}
