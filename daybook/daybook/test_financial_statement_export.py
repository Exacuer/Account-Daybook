from frappe.tests import UnitTestCase

from daybook.daybook.financial_statement_export import get_financial_statement_rows

COLUMNS = [
	{"fieldname": "account", "label": "Account", "fieldtype": "Link"},
	{"fieldname": "acc_number", "label": "Account Number", "fieldtype": "Data", "hidden": 1},
	{"fieldname": "mar_2026", "label": "Mar 2026", "fieldtype": "Currency"},
	{"fieldname": "total", "label": "Total", "fieldtype": "Currency"},
	{"fieldname": "hidden_value", "label": "Hidden", "fieldtype": "Currency", "hidden": 1},
]

RESULT = [
	{"account_name": "Income", "indent": 0, "mar_2026": 150, "total": 150},
	{"account_name": "Direct Income", "indent": 1, "mar_2026": 150, "total": 150},
	{"account_name": "Sales", "indent": 2, "mar_2026": 100, "total": 100},
	{"account_name": "Service", "indent": 2, "mar_2026": 50, "total": 50},
	{"account_name": "'Total Income (Credit)'", "mar_2026": 150, "total": 150},
	{},
	{"account_name": "'Profit for the year'", "mar_2026": 150, "total": 150},
	{"mar_2026": 150, "total": 150},
]


class TestFinancialStatementExport(UnitTestCase):
	def test_rows_are_hierarchical_with_visible_value_columns(self):
		rows = get_financial_statement_rows(COLUMNS, RESULT)

		self.assertEqual(rows[0], ["Level 1", "Level 2", "Level 3", "Mar 2026", "Total"])
		self.assertEqual(rows[1], ["Income", "", "", 150, 150])
		self.assertEqual(rows[3], ["Income", "Direct Income", "Sales", 100, 100])
		self.assertEqual(rows[4], ["Income", "Direct Income", "Service", 50, 50])
		self.assertEqual(rows[5], ["Total Income (Credit)", "", "", 150, 150])
		self.assertEqual(rows[6], ["Profit for the year", "", "", 150, 150])
		self.assertEqual(len(rows), 7)
