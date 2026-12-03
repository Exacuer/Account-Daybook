# Copyright (c) 2026, Daybook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import date_diff, flt, getdate, now_datetime

from daybook.buying.purchase_order.bank_guarantee import sync_po_row

RETURN = "Return"
EXTEND = "Extend"

ACTIVE = "Active"
EXTENDED = "Extended"
PARTIALLY_RETURNED = "Partially Returned"
PARTIALLY_RETURNED_AND_EXTENDED = "Partially Returned & Extended"
RETURNED = "Returned"


class BankGuaranteeAction(Document):
	"""Return (fully or partly) or extend a submitted Bank Guarantee; applied to the BG on approval (submit)."""

	def validate(self):
		self.set_bank_guarantee_details()
		if self.current_status == RETURNED:
			frappe.throw(
				_("Bank Guarantee {0} is already returned.").format(frappe.bold(self.bank_guarantee)),
				title=_("Bank Guarantee Returned"),
			)
		if self.action_type == RETURN:
			self.validate_return()
		else:
			self.validate_extend()

	def set_bank_guarantee_details(self):
		"""Copy the BG's live values; on approval these become the values restored on cancel."""
		bg = frappe.get_doc("Bank Guarantee", self.bank_guarantee)
		if bg.docstatus != 1:
			frappe.throw(_("Bank Guarantee {0} is not submitted.").format(frappe.bold(bg.name)))
		self.bank_guarantee_number = bg.bank_guarantee_number
		self.supplier = bg.supplier
		self.purchase_order = bg.reference_docname if bg.reference_doctype == "Purchase Order" else None
		self.bg_amount = bg.amount
		self.current_status = bg.bg_status
		self.current_balance = bg.balance_amount
		self.current_end_date = bg.end_date
		self.current_claim_expiry_date = bg.claim_expiry_date

	def validate_return(self):
		if not 0 < flt(self.return_amount) <= flt(self.current_balance):
			frappe.throw(
				_("Return Amount must be more than zero and not more than the balance {0}.").format(
					frappe.format(self.current_balance, {"fieldtype": "Currency"})
				)
			)
		self.balance_after = flt(self.current_balance) - flt(self.return_amount)
		self.new_end_date = self.new_claim_expiry_date = None

	def validate_extend(self):
		if self.current_end_date and getdate(self.new_end_date) <= getdate(self.current_end_date):
			frappe.throw(_("New BG Expiry Date must be after the current BG Expiry Date."))
		if self.new_claim_expiry_date and getdate(self.new_claim_expiry_date) < getdate(self.new_end_date):
			frappe.throw(_("New Claim Expiry Date cannot be before New BG Expiry Date."))
		self.return_amount = 0
		self.balance_after = self.current_balance

	def before_submit(self):
		self.approved_by = frappe.session.user
		self.approved_on = now_datetime()

	def on_submit(self):
		self.update_bank_guarantee(self.get_values_after_action())

	def on_cancel(self):
		self.validate_is_latest_action()
		self.update_bank_guarantee(
			{
				"bg_status": self.current_status,
				"balance_amount": self.current_balance,
				"end_date": self.current_end_date,
				"claim_expiry_date": self.current_claim_expiry_date,
			}
		)

	def get_values_after_action(self):
		was_extended = self.current_status in (EXTENDED, PARTIALLY_RETURNED_AND_EXTENDED)
		was_partially_returned = self.current_status in (PARTIALLY_RETURNED, PARTIALLY_RETURNED_AND_EXTENDED)
		if self.action_type == EXTEND:
			return {
				"bg_status": get_bg_status(is_extended=True, is_partially_returned=was_partially_returned),
				"end_date": self.new_end_date,
				"claim_expiry_date": self.new_claim_expiry_date or self.current_claim_expiry_date,
			}
		return {
			"bg_status": get_bg_status(is_extended=was_extended, is_partially_returned=True)
			if self.balance_after
			else RETURNED,
			"balance_amount": self.balance_after,
		}

	def update_bank_guarantee(self, values):
		bg = frappe.get_doc("Bank Guarantee", self.bank_guarantee)
		if "end_date" in values and bg.start_date:
			values["validity"] = date_diff(values["end_date"], bg.start_date) + 1
		bg.db_set(values)
		bg.add_comment(
			"Info",
			_("{0} {1} by {2}").format(
				_(self.action_type),
				_("cancelled") if self.docstatus == 2 else _("approved"),
				frappe.get_desk_link(self.doctype, self.name),
			),
		)
		sync_po_row(bg)

	def validate_is_latest_action(self):
		"""The restore values are the BG's state before this action, so only the latest one can be undone."""
		later = frappe.db.exists(
			self.doctype,
			{
				"bank_guarantee": self.bank_guarantee,
				"docstatus": 1,
				"approved_on": (">", self.approved_on),
				"name": ("!=", self.name),
			},
		)
		if later:
			frappe.throw(
				_("Cancel the later action {0} on this Bank Guarantee first.").format(frappe.bold(later)),
				title=_("Not the Latest Action"),
			)


def get_bg_status(is_extended, is_partially_returned):
	if is_extended and is_partially_returned:
		return PARTIALLY_RETURNED_AND_EXTENDED
	if is_partially_returned:
		return PARTIALLY_RETURNED
	return EXTENDED if is_extended else ACTIVE
