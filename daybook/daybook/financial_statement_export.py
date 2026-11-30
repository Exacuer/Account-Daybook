import json

import frappe
from frappe import _
from frappe.desk.query_report import run
from frappe.utils.xlsxutils import build_xlsx_response

REPORTS = ("Profit and Loss Statement", "Balance Sheet", "Trial Balance")
VALUE_FIELDTYPES = ("Currency", "Float", "Int", "Percent")


def get_value_columns(columns: list[dict]) -> list[dict]:
	return [
		column
		for column in map(frappe._dict, columns)
		if column.fieldtype in VALUE_FIELDTYPES and not column.hidden
	]


def get_rows_with_path(result: list[dict]) -> list[dict]:
	"""Report rows with their `path` of account names from the root, built from `indent`."""
	rows, path = [], []
	for row in map(frappe._dict, result):
		label = (row.account_name or row.account or "").strip("'")
		if not label:
			continue
		path = [*path[: int(row.indent or 0)], label]
		row.path = path
		rows.append(row)
	return rows


def get_financial_statement_rows(columns: list[dict], result: list[dict]) -> list[list]:
	rows = get_rows_with_path(result)
	value_columns = get_value_columns(columns)
	depth = max((len(row.path) for row in rows), default=1)

	header = [_("Level {0}").format(level) for level in range(1, depth + 1)]
	header += [_(column.label) for column in value_columns]
	output = [header]

	for row in rows:
		levels = row.path + [""] * (depth - len(row.path))
		output.append(levels + [row.get(column.fieldname) for column in value_columns])

	return output


@frappe.whitelist()
def export_financial_statement(report_name: str, filters: str | dict):
	if report_name not in REPORTS:
		frappe.throw(_("Export is not supported for report {0}").format(report_name))
	if isinstance(filters, str):
		filters = json.loads(filters)

	report = run(report_name, filters, ignore_prepared_report=True)
	rows = get_financial_statement_rows(report.get("columns") or [], report.get("result") or [])
	build_xlsx_response(rows, f"{_(report_name)} - {filters.get('company')}")
