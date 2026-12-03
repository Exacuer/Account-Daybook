"""Existing Bank Guarantees start Active with their full amount as balance (runs before any Bank Guarantee Action exists)."""

import frappe

from daybook.setup.install import run as setup_customisations


def execute():
	# Patches run before after_migrate, so make sure the custom fields exist first.
	setup_customisations()
	frappe.db.sql(
		"""update `tabBank Guarantee`
		set bg_status = 'Active', balance_amount = amount"""
	)
	frappe.db.sql(
		"""update `tabPurchase Order Bank Guarantee` row
		join `tabBank Guarantee` bg on bg.name = row.bank_guarantee
		set row.bg_status = bg.bg_status, row.balance_amount = bg.balance_amount"""
	)
