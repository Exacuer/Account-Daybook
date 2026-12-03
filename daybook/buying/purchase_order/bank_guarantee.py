"""Bank Guarantee <-> Purchase Order.

- Purchase Order form -> Create -> Bank Guarantee: make_bank_guarantee() opens a new ERPNext
  Bank Guarantee pre-filled from the PO (button in public/js/buying/purchase_order.js).
- Bank Guarantee submit: the BG is added as a row in the PO's "Bank Guarantee" tab
  (Purchase Order Bank Guarantee table); cancel removes that row again.
- Return (full or partial) / Extend: a Bank Guarantee Action, applied on approval; sync_po_row()
  then copies the BG's new status, balance and dates to the PO row.
"""

import frappe
from frappe import _
from frappe.utils import getdate, nowdate

PO = "Purchase Order"


@frappe.whitelist()
def make_bank_guarantee(source_name: str):
	po = frappe.get_doc(PO, source_name)
	po.check_permission("read")
	if po.docstatus != 1:
		frappe.throw(_("Submit the Purchase Order before creating a Bank Guarantee."))

	bg = frappe.new_doc("Bank Guarantee")
	bg.update(
		{
			# ERPNext ties "Providing" to Purchase Order (and "Receiving" to Sales Order).
			"bg_type": "Providing",
			"reference_doctype": PO,
			"reference_docname": po.name,
			"supplier": po.supplier,
			"project": po.project,
			"start_date": nowdate(),
			"name_of_beneficiary": po.company,
		}
	)
	return bg


def is_po_bank_guarantee(doc):
	return doc.reference_doctype == PO and doc.reference_docname


def validate(doc, method=None):
	"""Bank Guarantee validate: a new BG starts Active with its full amount; a PO BG needs the PO tab's dates."""
	doc.bg_status = "Active"
	doc.balance_amount = doc.amount
	if not is_po_bank_guarantee(doc):
		return
	if doc.amount is not None and doc.amount <= 0:
		frappe.throw(_("Amount must be greater than zero."))
	if not doc.end_date:
		frappe.throw(_("End Date (BG Expiry Date) is required."), title=_("Missing BG Expiry Date"))
	if getdate(doc.end_date) < getdate(doc.start_date):
		frappe.throw(_("End Date (BG Expiry Date) cannot be before Start Date (BG Date)."))
	if doc.claim_expiry_date and getdate(doc.claim_expiry_date) < getdate(doc.end_date):
		frappe.throw(_("Claim Expiry Date cannot be before End Date (BG Expiry Date)."))


def on_submit(doc, method=None):
	if not is_po_bank_guarantee(doc):
		return
	po = frappe.get_doc(PO, doc.reference_docname)
	if po.docstatus != 1:
		frappe.throw(_("Purchase Order {0} is not submitted.").format(frappe.bold(po.name)))

	po.append(
		"bank_guarantees",
		{
			"bank_guarantee": doc.name,
			"bank_guarantee_no": doc.bank_guarantee_number,
			"bg_date": doc.start_date,
			"bg_amount": doc.amount,
			"bg_expiry_date": doc.end_date,
			"claim_expiry_date": doc.claim_expiry_date,
			"bg_status": doc.bg_status,
			"balance_amount": doc.balance_amount,
			"bank_name": doc.bank,
			"attachment": doc.attachment,
			"remarks": doc.remarks,
		},
	)
	save_po(po)


def on_cancel(doc, method=None):
	if not is_po_bank_guarantee(doc) or not frappe.db.exists(PO, doc.reference_docname):
		return
	po = frappe.get_doc(PO, doc.reference_docname)
	rows = [row for row in po.get("bank_guarantees") if row.bank_guarantee != doc.name]
	if len(rows) != len(po.get("bank_guarantees")):
		po.set("bank_guarantees", rows)
		save_po(po)


def sync_po_row(bg):
	"""Copy a BG's status, balance and dates, changed by a Bank Guarantee Action, to its PO row."""
	if not is_po_bank_guarantee(bg) or not frappe.db.exists(PO, bg.reference_docname):
		return
	po = frappe.get_doc(PO, bg.reference_docname)
	for row in po.get("bank_guarantees"):
		if row.bank_guarantee == bg.name:
			row.update(
				{
					"bg_status": bg.bg_status,
					"balance_amount": bg.balance_amount,
					"bg_expiry_date": bg.end_date,
					"claim_expiry_date": bg.claim_expiry_date,
				}
			)
	save_po(po)


def save_po(po):
	# Whoever may submit the BG may update the PO's BG tab, even without PO write access.
	po.flags.ignore_permissions = True
	po.save()
