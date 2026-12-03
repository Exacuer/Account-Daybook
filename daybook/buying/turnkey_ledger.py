"""Purchase Receipt / Purchase Invoice made against a Turnkey PO post no stock or accounting entries.

Wired through override_doctype_class in hooks.py.
"""

import frappe
from erpnext.accounts.doctype.purchase_invoice.purchase_invoice import PurchaseInvoice
from erpnext.stock.doctype.purchase_receipt.purchase_receipt import PurchaseReceipt
from frappe import _

from daybook.buying.purchase_order.po_type import is_turnkey_voucher


class TurnkeyLedgerSkip:
	@property
	def is_turnkey(self):
		purchase_orders = {row.purchase_order for row in self.items if row.purchase_order}
		if not purchase_orders:
			return False
		po_types = frappe.get_all(
			"Purchase Order", filters={"name": ("in", list(purchase_orders))}, pluck="po_type"
		)
		try:
			return is_turnkey_voucher(po_types)
		except ValueError:
			frappe.throw(
				_("Items from Turnkey and non-Turnkey Purchase Orders cannot be in the same {0}.").format(
					_(self.doctype)
				),
				title=_("Mixed PO Types"),
			)

	def validate(self):
		super().validate()
		self.is_turnkey  # throws on mixed PO types

	def update_stock_ledger(self, *args, **kwargs):
		if not self.is_turnkey:
			return super().update_stock_ledger(*args, **kwargs)
		self.update_ordered_and_reserved_qty()

	def make_gl_entries(self, *args, **kwargs):
		if not self.is_turnkey:
			return super().make_gl_entries(*args, **kwargs)

	def repost_future_sle_and_gle(self, *args, **kwargs):
		if not self.is_turnkey:
			return super().repost_future_sle_and_gle(*args, **kwargs)


class TurnkeyPurchaseReceipt(TurnkeyLedgerSkip, PurchaseReceipt):
	pass


class TurnkeyPurchaseInvoice(TurnkeyLedgerSkip, PurchaseInvoice):
	pass
