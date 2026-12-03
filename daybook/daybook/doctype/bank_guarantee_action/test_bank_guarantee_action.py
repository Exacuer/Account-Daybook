# Copyright (c) 2026, Daybook and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, getdate, nowdate


def make_bank_guarantee(amount=1000):
	supplier = frappe.db.get_value("Supplier", {"disabled": 0}, "name")
	bank = (
		frappe.db.get_value("Bank", {}, "name")
		or frappe.get_doc({"doctype": "Bank", "bank_name": "_Test BG Bank"}).insert().name
	)
	bg = frappe.get_doc(
		{
			"doctype": "Bank Guarantee",
			"bg_type": "Providing",
			"supplier": supplier,
			"amount": amount,
			"start_date": nowdate(),
			"end_date": add_days(nowdate(), 30),
			"bank": bank,
			"bank_guarantee_number": frappe.generate_hash(length=10),
			"name_of_beneficiary": "_Test Beneficiary",
		}
	).insert()
	bg.submit()
	return bg


def make_action(bg, action_type, **values):
	action = frappe.get_doc(
		{"doctype": "Bank Guarantee Action", "bank_guarantee": bg.name, "action_type": action_type, **values}
	).insert()
	action.submit()
	return action


class TestBankGuaranteeAction(IntegrationTestCase):
	def test_partial_then_full_return(self):
		bg = make_bank_guarantee(1000)
		self.assertEqual((bg.bg_status, bg.balance_amount), ("Active", 1000))

		make_action(bg, "Return", return_amount=400)
		bg.reload()
		self.assertEqual((bg.bg_status, bg.balance_amount), ("Partially Returned", 600))

		make_action(bg, "Return", return_amount=600)
		bg.reload()
		self.assertEqual((bg.bg_status, bg.balance_amount), ("Returned", 0))
		self.assertRaises(
			frappe.ValidationError, make_action, bg, "Extend", new_end_date=add_days(nowdate(), 90)
		)

	def test_return_amount_must_be_within_balance(self):
		bg = make_bank_guarantee(1000)
		self.assertRaises(frappe.ValidationError, make_action, bg, "Return", return_amount=1001)
		self.assertRaises(frappe.ValidationError, make_action, bg, "Return", return_amount=0)

	def test_full_return(self):
		bg = make_bank_guarantee(1000)
		action = make_action(bg, "Return", return_amount=1000)
		self.assertEqual(action.balance_after, 0)
		bg.reload()
		self.assertEqual((bg.bg_status, bg.balance_amount), ("Returned", 0))

	def test_extend_and_cancel_restores(self):
		bg = make_bank_guarantee()
		old_end_date = bg.end_date
		new_end_date = add_days(nowdate(), 90)
		self.assertRaises(frappe.ValidationError, make_action, bg, "Extend", new_end_date=nowdate())

		action = make_action(
			bg, "Extend", new_end_date=new_end_date, new_claim_expiry_date=add_days(nowdate(), 120)
		)
		bg.reload()
		self.assertEqual(
			(bg.bg_status, getdate(bg.end_date), bg.validity), ("Extended", getdate(new_end_date), 91)
		)

		action.cancel()
		bg.reload()
		self.assertEqual((bg.bg_status, getdate(bg.end_date)), ("Active", getdate(old_end_date)))

	def test_partial_return_and_extend_in_either_order(self):
		for first, second in ((("Return", 300), ("Extend", None)), (("Extend", None), ("Return", 300))):
			bg = make_bank_guarantee(1000)
			statuses = []
			for action_type, amount in (first, second):
				if action_type == "Return":
					make_action(bg, "Return", return_amount=amount)
				else:
					make_action(bg, "Extend", new_end_date=add_days(bg.end_date, 30))
				bg.reload()
				statuses.append(bg.bg_status)
			self.assertEqual(statuses[-1], "Partially Returned & Extended")
			self.assertIn(statuses[0], ("Partially Returned", "Extended"))

		make_action(bg, "Return", return_amount=700)
		bg.reload()
		self.assertEqual((bg.bg_status, bg.balance_amount), ("Returned", 0))

	def test_cancel_restores_combined_status(self):
		bg = make_bank_guarantee(1000)
		make_action(bg, "Return", return_amount=200)
		bg.reload()
		extend = make_action(bg, "Extend", new_end_date=add_days(bg.end_date, 30))
		extend.cancel()
		bg.reload()
		self.assertEqual(bg.bg_status, "Partially Returned")

	def test_only_latest_action_can_be_cancelled(self):
		bg = make_bank_guarantee(1000)
		first = make_action(bg, "Return", return_amount=100)
		make_action(bg, "Return", return_amount=200)
		first.reload()
		self.assertRaises(frappe.ValidationError, first.cancel)
