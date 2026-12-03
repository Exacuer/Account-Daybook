"""Run: bench --site <site> run-tests --module daybook.buying.purchase_order.test_po_type"""

import unittest

from daybook.buying.purchase_order.po_type import (
	CAPEX,
	GENERAL,
	OPEX,
	TURNKEY,
	determine_po_type,
	is_turnkey_voucher,
)


class TestDeterminePOType(unittest.TestCase):
	def test_only_capex(self):
		self.assertEqual(determine_po_type([CAPEX, CAPEX]), CAPEX)

	def test_only_opex(self):
		self.assertEqual(determine_po_type([OPEX]), OPEX)

	def test_capex_and_opex_is_general(self):
		self.assertEqual(determine_po_type([CAPEX, OPEX]), GENERAL)
		self.assertEqual(determine_po_type([CAPEX, OPEX, TURNKEY]), GENERAL)

	def test_only_turnkey(self):
		self.assertEqual(determine_po_type([TURNKEY, TURNKEY]), TURNKEY)

	def test_unclassified_items_are_ignored(self):
		self.assertEqual(determine_po_type([None, "", CAPEX]), CAPEX)

	def test_no_classified_items_is_blank(self):
		self.assertEqual(determine_po_type([]), "")
		self.assertEqual(determine_po_type([None, ""]), "")


class TestIsTurnkeyVoucher(unittest.TestCase):
	def test_all_turnkey(self):
		self.assertTrue(is_turnkey_voucher([TURNKEY, TURNKEY]))

	def test_no_turnkey(self):
		self.assertFalse(is_turnkey_voucher([CAPEX, OPEX, None]))
		self.assertFalse(is_turnkey_voucher([]))

	def test_mixed_raises(self):
		with self.assertRaises(ValueError):
			is_turnkey_voucher([TURNKEY, CAPEX])
		with self.assertRaises(ValueError):
			is_turnkey_voucher([TURNKEY, None])
