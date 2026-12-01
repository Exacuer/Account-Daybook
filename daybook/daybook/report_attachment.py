import functools
from collections import defaultdict
from collections.abc import Callable

import frappe
from frappe import _
from frappe.desk import query_report
from frappe.utils import create_batch

FIELDNAME = "has_attachment"
LEDGER_DOCTYPES = ("GL Entry", "Payment Ledger Entry", "Stock Ledger Entry")
BATCH_SIZE = 1000

Document = tuple[str, str]


def patch_query_report_run():
	"""Wrap `frappe.desk.query_report.run` so every query report and its export get the Attachment column."""
	if not getattr(query_report.run, "adds_attachment_column", False):
		query_report.run = get_run_with_attachment_column(query_report.run)


def get_run_with_attachment_column(run: Callable) -> Callable:
	@functools.wraps(run)
	def run_with_attachment_column(*args, **kwargs):
		result = run(*args, **kwargs)
		report_name = kwargs.get("report_name") or args[0]
		add_attachment_column(result, frappe.get_cached_value("Report", report_name, "ref_doctype"))
		return result

	run_with_attachment_column.adds_attachment_column = True
	return frappe.whitelist()(run_with_attachment_column)


def add_attachment_column(result: dict, ref_doctype: str | None):
	"""Add a Yes/No `has_attachment` value to every row that names a document."""
	columns = [query_report.get_column_as_dict(column) for column in result.get("columns") or []]
	if any(column.get("fieldname") == FIELDNAME for column in columns):
		return

	get_row_document = get_row_document_getter(columns, ref_doctype)
	rows = [row for row in result.get("result") or [] if isinstance(row, dict)]
	row_documents = [(row, get_row_document(row)) for row in rows] if get_row_document else []
	row_documents = [(row, document) for row, document in row_documents if all(document)]
	if not row_documents:
		return

	owners = get_owner_documents({document for _row, document in row_documents})
	attached = get_attached_documents(set(owners.values()))
	for row, document in row_documents:
		row[FIELDNAME] = _("Yes") if owners.get(document) in attached else _("No")

	result["columns"].append(
		{"label": _("Attachment"), "fieldname": FIELDNAME, "fieldtype": "Data", "width": 100}
	)


def get_row_document_getter(columns: list[dict], ref_doctype: str | None) -> Callable | None:
	"""Read each row's document from the first Dynamic Link column, else a Link column to the report's doctype."""
	for column in columns:
		if column.get("fieldtype") == "Dynamic Link" and column.get("options"):
			name_field, doctype_field = column["fieldname"], column["options"]
			return lambda row: (row.get(doctype_field), row.get(name_field))

	for column in columns:
		if ref_doctype and column.get("fieldtype") == "Link" and column.get("options") == ref_doctype:
			name_field = column["fieldname"]
			return lambda row: (ref_doctype, row.get(name_field))

	return None


def get_owner_documents(documents: set[Document]) -> dict[Document, Document]:
	"""Map each document to the one its attachments live on: child rows to the parent, ledger entries to the voucher."""
	owners = {}
	for doctype, names in group_by_doctype(documents).items():
		if not frappe.db.exists("DocType", doctype):
			continue
		if doctype in LEDGER_DOCTYPES:
			owners.update(get_linked_owners(doctype, names, "voucher_type", "voucher_no"))
		elif frappe.get_meta(doctype).istable:
			owners.update(get_linked_owners(doctype, names, "parenttype", "parent"))
		else:
			owners.update({(doctype, name): (doctype, name) for name in names})
	return owners


def get_linked_owners(doctype: str, names: list[str], doctype_field: str, name_field: str) -> dict:
	owners = {}
	for batch in create_batch(names, BATCH_SIZE):
		for row in frappe.get_all(
			doctype, filters={"name": ["in", batch]}, fields=["name", doctype_field, name_field]
		):
			owners[(doctype, row.name)] = (row[doctype_field], row[name_field])
	return owners


def get_attached_documents(documents: set[Document]) -> set[Document]:
	attached = set()
	for doctype, names in group_by_doctype(documents).items():
		for batch in create_batch(names, BATCH_SIZE):
			attached.update(
				(doctype, name)
				for name in frappe.get_all(
					"File",
					filters={
						"attached_to_doctype": doctype,
						"attached_to_name": ["in", batch],
						"is_folder": 0,
					},
					pluck="attached_to_name",
					distinct=True,
				)
			)
	return attached


def group_by_doctype(documents: set[Document]) -> dict[str, list[str]]:
	names_by_doctype = defaultdict(list)
	for doctype, name in documents:
		if doctype and name:
			names_by_doctype[doctype].append(name)
	return names_by_doctype
