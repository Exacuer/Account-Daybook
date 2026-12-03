"""Purchase Order doc_events (wired in hooks.py)."""

import frappe
from frappe import _
from frappe.utils import getdate

from daybook.buying.purchase_order.annexure import validate_annexure
from daybook.buying.purchase_order.po_type import determine_po_type
from daybook.projects.project.queries import get_project_links


def validate(doc, method=None):
	set_po_type(doc)
	validate_project_plant_and_site(doc)
	validate_bank_guarantees(doc)
	validate_annexure(doc)


def before_update_after_submit(doc, method=None):
	# The Bank Guarantee table stays editable after submit; validate() does not run then.
	validate_bank_guarantees(doc)


def validate_bank_guarantees(doc):
	"""Fill Supplier / Purchase Order on every BG row and check the BG dates and numbers."""
	seen = set()
	for row in doc.get("bank_guarantees"):
		row.supplier = doc.supplier
		row.purchase_order = doc.name

		bg_no = (row.bank_guarantee_no or "").strip()
		if bg_no in seen:
			frappe.throw(
				_("Row #{0}: Bank Guarantee No. {1} is already added.").format(row.idx, frappe.bold(bg_no)),
				title=_("Duplicate Bank Guarantee"),
			)
		seen.add(bg_no)

		if row.bg_amount is not None and row.bg_amount <= 0:
			frappe.throw(_("Row #{0}: BG Amount must be greater than zero.").format(row.idx))
		if row.bg_date and row.bg_expiry_date and getdate(row.bg_expiry_date) < getdate(row.bg_date):
			frappe.throw(_("Row #{0}: BG Expiry Date cannot be before BG Date.").format(row.idx))
		if row.bg_expiry_date and row.claim_expiry_date and getdate(row.claim_expiry_date) < getdate(row.bg_expiry_date):
			frappe.throw(_("Row #{0}: Claim Expiry Date cannot be before BG Expiry Date.").format(row.idx))


def set_po_type(doc):
	"""Fill the PO header's PO Type from the Item Type selected on each item row.

	The header field is editable, so a value the user chose is kept; it is only derived
	when blank (covers data import, the REST API and mapped documents). In the form,
	public/js/buying/purchase_order.js re-derives it whenever an Item Type changes.
	"""
	if doc.po_type:
		return
	doc.po_type = determine_po_type(row.po_type for row in doc.items)


def validate_project_plant_and_site(doc):
	"""Plant and Site must be ones added to the selected Project (Project -> Plants / Sites tables)."""
	for fieldname, doctype, label, table_label in (
		("plant", "Plant", _("Plant"), _("Plants")),
		("site", "Sites", _("Site"), _("Sites")),
	):
		value = doc.get(fieldname)
		if not value:
			continue
		if not doc.project:
			frappe.throw(
				_("Select a Project before setting {0}.").format(label), title=_("Project Required")
			)
		if value not in get_project_links(doc.project, doctype):
			frappe.throw(
				_("{0} {1} is not linked to Project {2}. Add it in the Project's {3} table first.").format(
					label, frappe.bold(value), frappe.bold(doc.project), table_label
				),
				title=_("Invalid {0}").format(label),
			)
