from unittest.mock import patch

from frappe.tests import UnitTestCase

from daybook.daybook import report_attachment
from daybook.daybook.report_attachment import FIELDNAME, add_attachment_column, get_row_document_getter

DYNAMIC_LINK_COLUMNS = [
	{"fieldname": "voucher_type", "label": "Voucher Type", "fieldtype": "Data"},
	{
		"fieldname": "voucher_no",
		"label": "Voucher No",
		"fieldtype": "Dynamic Link",
		"options": "voucher_type",
	},
]


def get_result(columns, rows):
	return {"columns": list(columns), "result": rows}


class TestReportAttachment(UnitTestCase):
	def test_row_document_comes_from_dynamic_link_column(self):
		get_row_document = get_row_document_getter(DYNAMIC_LINK_COLUMNS, "GL Entry")

		self.assertEqual(
			get_row_document({"voucher_type": "Sales Invoice", "voucher_no": "SI-1"}),
			("Sales Invoice", "SI-1"),
		)

	def test_row_document_falls_back_to_link_column_of_report_doctype(self):
		columns = [
			{"fieldname": "customer", "fieldtype": "Link", "options": "Customer"},
			{"fieldname": "invoice", "fieldtype": "Link", "options": "Sales Invoice"},
		]
		get_row_document = get_row_document_getter(columns, "Sales Invoice")

		self.assertEqual(get_row_document({"customer": "C-1", "invoice": "SI-1"}), ("Sales Invoice", "SI-1"))
		self.assertIsNone(get_row_document_getter(columns, "Purchase Invoice"))

	@patch.object(report_attachment, "get_attached_documents")
	@patch.object(report_attachment, "get_owner_documents")
	def test_rows_get_yes_or_no_from_owner_attachments(self, get_owner_documents, get_attached_documents):
		get_owner_documents.return_value = {
			("Sales Invoice", "SI-1"): ("Sales Invoice", "SI-1"),
			("GL Entry", "GLE-1"): ("Sales Invoice", "SI-1"),
			("Payment Entry", "PE-1"): ("Payment Entry", "PE-1"),
		}
		get_attached_documents.return_value = {("Sales Invoice", "SI-1")}
		rows = [
			{"voucher_type": "Sales Invoice", "voucher_no": "SI-1"},
			{"voucher_type": "GL Entry", "voucher_no": "GLE-1"},
			{"voucher_type": "Payment Entry", "voucher_no": "PE-1"},
			{"voucher_type": "", "voucher_no": ""},
		]
		result = get_result(DYNAMIC_LINK_COLUMNS, rows)

		add_attachment_column(result, None)

		self.assertEqual([row.get(FIELDNAME) for row in rows], ["Yes", "Yes", "No", None])
		self.assertEqual(result["columns"][-1]["fieldname"], FIELDNAME)

	def test_report_without_document_column_is_unchanged(self):
		columns = [{"fieldname": "company", "fieldtype": "Data"}]
		result = get_result(columns, [{"company": "A"}])

		add_attachment_column(result, None)

		self.assertEqual(result, get_result(columns, [{"company": "A"}]))
