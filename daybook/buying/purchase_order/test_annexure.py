"""Run: bench --site <site> run-tests --module daybook.buying.purchase_order.test_annexure"""

import json
import os
import unittest

import frappe

from daybook.buying.purchase_order.annexure import (
	ANNEXURE_HEADINGS,
	heading_sort_key,
	is_blank_html,
	validate_annexure,
)

CHILD_DOCTYPE_JSON = os.path.join(
	os.path.dirname(__file__),
	"..",
	"..",
	"daybook",
	"doctype",
	"purchase_order_annexure_clause",
	"purchase_order_annexure_clause.json",
)


class TestAnnexureHeadings(unittest.TestCase):
	def test_child_doctype_options_match_heading_list(self):
		with open(CHILD_DOCTYPE_JSON) as f:
			fields = {df["fieldname"]: df for df in json.load(f)["fields"]}
		options = [o for o in fields["clause_heading"]["options"].split("\n") if o]
		self.assertEqual(options, list(ANNEXURE_HEADINGS))

	def test_sort_key_follows_heading_order(self):
		self.assertLess(heading_sort_key("Scope of Work"), heading_sort_key("Terms of Payment"))
		self.assertEqual(heading_sort_key("Unknown"), len(ANNEXURE_HEADINGS))


class TestBlankHtml(unittest.TestCase):
	def test_blank_values(self):
		for value in (None, "", "<div><p><br></p></div>", "<p>&nbsp;</p>", "<p> </p>"):
			self.assertTrue(is_blank_html(value), value)

	def test_text_is_not_blank(self):
		self.assertFalse(is_blank_html("<p>30% advance</p>"))


class TestValidateAnnexure(unittest.TestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.template = frappe.get_doc(
			{
				"doctype": "Terms and Conditions",
				"title": "_Test Annexure Payment 30/50/20",
				"buying": 1,
				"clause_heading": "Terms of Payment",
				"terms": "<p>30% against order acceptance.</p>",
			}
		).insert(ignore_if_duplicate=True)

	def tearDown(self):
		frappe.db.rollback()

	def test_blank_details_are_filled_from_template(self):
		doc = frappe.get_doc(
			{
				"doctype": "Purchase Order",
				"annexure_clauses": [
					{"clause_heading": "Terms of Payment", "terms_template": self.template.name}
				],
			}
		)
		validate_annexure(doc)
		self.assertIn("30% against order acceptance", doc.annexure_clauses[0].details)

	def test_edited_details_are_kept(self):
		doc = frappe.get_doc(
			{
				"doctype": "Purchase Order",
				"annexure_clauses": [
					{
						"clause_heading": "Terms of Payment",
						"terms_template": self.template.name,
						"details": "<p>100% advance.</p>",
					}
				],
			}
		)
		validate_annexure(doc)
		self.assertEqual(doc.annexure_clauses[0].details, "<p>100% advance.</p>")

	def test_template_of_other_heading_is_rejected(self):
		doc = frappe.get_doc(
			{
				"doctype": "Purchase Order",
				"annexure_clauses": [
					{"clause_heading": "Arbitration", "terms_template": self.template.name}
				],
			}
		)
		self.assertRaises(frappe.ValidationError, validate_annexure, doc)

	def test_row_without_details_is_rejected(self):
		doc = frappe.get_doc(
			{"doctype": "Purchase Order", "annexure_clauses": [{"clause_heading": "General"}]}
		)
		self.assertRaises(frappe.ValidationError, validate_annexure, doc)
