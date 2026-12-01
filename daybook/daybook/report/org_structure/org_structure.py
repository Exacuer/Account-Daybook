# Copyright (c) 2026, Daybook and contributors
# For license information, please see license.txt

"""Org Structure: Company -> Segment -> Plant -> Site -> GST -> Project -> Cost Centres -> Profit Centre.

One row per (non-group) Cost Centre of each Company. The company-level columns are shown
only on the company's first row, like the "High-Level Scope of Work" sheet.

Company.segment is visible; Company.project / plant / site are hidden custom fields
(see daybook.setup.custom_fields.company). The Plant is the Profit Centre.

"Company" is a Link column. "Project Name" and "Cost Centre Code" are clickable too: each row also carries the hidden
document names `project` / `cost_center`, which org_structure.js turns into links.

Transaction columns (Sales Orders, Purchase Orders, GRN, Payment Entries, ...) show, on the
company's first row, how many documents exist against the company (Draft + Submitted, not
Cancelled), optionally within From / To Date. Each count links to that doctype's list view
filtered the same way, via the hidden `_links` map on the row.
"""

import json
from urllib.parse import urlencode

import frappe
from frappe import _
from frappe.query_builder.functions import Count

# (doctype, column label, date field used by the From / To Date filters)
TRANSACTION_DOCTYPES = (
	("Material Request", "Material Requests", "transaction_date"),
	("Purchase Order", "Purchase Orders", "transaction_date"),
	("Purchase Receipt", "GRN (Purchase Receipt)", "posting_date"),
	("Purchase Invoice", "Purchase Invoices", "posting_date"),
	("Sales Order", "Sales Orders", "transaction_date"),
	("Delivery Note", "Delivery Notes", "posting_date"),
	("Sales Invoice", "Sales Invoices", "posting_date"),
	("Payment Entry", "Payment Entries", "posting_date"),
	("Journal Entry", "Journal Entries", "posting_date"),
	("Expense Claim", "Expense Claims", "posting_date"),
)

COMPANY_COLUMNS = ("company", "segment", "plant", "site", "gstin", "project", "project_name", "profit_centre", "profit_centre_code")


def execute(filters=None):
	filters = frappe._dict(filters or {})
	return get_columns(), get_data(filters)


def get_transaction_doctypes():
	"""TRANSACTION_DOCTYPES that exist on this site (Expense Claim needs HRMS)."""
	return [t for t in TRANSACTION_DOCTYPES if frappe.db.exists("DocType", t[0])]


def txn_fieldname(doctype):
	return "txn_" + frappe.scrub(doctype)


def get_columns():
	return get_org_columns() + [
		{"label": _(label), "fieldname": txn_fieldname(doctype), "fieldtype": "Int", "width": 120}
		for doctype, label, _date_field in get_transaction_doctypes()
	] + [{"label": _("Total Entries"), "fieldname": "total_entries", "fieldtype": "Int", "width": 110}]


def get_org_columns():
	return [
		{"label": _("Company"), "fieldname": "company", "fieldtype": "Link", "options": "Company", "width": 180},
		{"label": _("Segment"), "fieldname": "segment", "fieldtype": "Data", "width": 120},
		{"label": _("Plant"), "fieldname": "plant", "fieldtype": "Data", "width": 150},
		{"label": _("Site"), "fieldname": "site", "fieldtype": "Data", "width": 130},
		{"label": _("GST"), "fieldname": "gstin", "fieldtype": "Data", "width": 150},
		{"label": _("Project Name"), "fieldname": "project_name", "fieldtype": "Data", "width": 160},
		{"label": _("Cost Centre Name"), "fieldname": "cost_centre", "fieldtype": "Data", "width": 160},
		{"label": _("Cost Centre Code"), "fieldname": "cost_centre_code", "fieldtype": "Data", "width": 120},
		{"label": _("Profit Centre Name"), "fieldname": "profit_centre", "fieldtype": "Data", "width": 150},
		{"label": _("Profit Centre Code"), "fieldname": "profit_centre_code", "fieldtype": "Data", "width": 130},
	]


def get_data(filters):
	companies = get_companies(filters)
	cost_centres = get_cost_centres([c.company for c in companies], filters)
	transactions = get_transaction_counts([c.company for c in companies], filters)

	data = []
	for company in companies:
		rows = cost_centres.get(company.company) or [frappe._dict()]
		for idx, cc in enumerate(rows):
			row = {
				"cost_center": cc.get("name"),
				"cost_centre": cc.get("cost_center_name"),
				"cost_centre_code": cc.get("cost_center_number"),
			}
			if idx == 0:
				row.update({col: company.get(col) for col in COMPANY_COLUMNS})
				row.update(transactions.get(company.company, {}))
			data.append(row)
	return data


def get_companies(filters):
	company = frappe.qb.DocType("Company")
	plant = frappe.qb.DocType("Plant")
	project = frappe.qb.DocType("Project")

	query = (
		frappe.qb.from_(company)
		.left_join(plant)
		.on(plant.name == company.plant)
		.left_join(project)
		.on(project.name == company.project)
		.select(
			company.name.as_("company"),
			company.segment,
			company.plant,
			company.site,
			company.project,
			project.project_name,
			plant.plant_name.as_("profit_centre"),
			plant.profit_centre_code,
		)
		.orderby(company.name)
	)

	# GSTIN comes from India Compliance; fall back to the standard Tax ID.
	gst_field = "gstin" if frappe.get_meta("Company").has_field("gstin") else "tax_id"
	query = query.select(company[gst_field].as_("gstin"))

	if filters.company:
		query = query.where(company.name.isin(frappe.parse_json(filters.company)))
	for field in ("segment", "project", "plant"):
		if filters.get(field):
			query = query.where(company[field] == filters.get(field))

	return query.run(as_dict=True)


def get_cost_centres(companies, filters):
	if not companies:
		return {}

	cc_filters = {"company": ["in", companies], "is_group": 0}
	if not filters.include_disabled_cost_centres:
		cc_filters["disabled"] = 0

	out = {}
	for cc in frappe.get_all(
		"Cost Center",
		filters=cc_filters,
		fields=["name", "company", "cost_center_name", "cost_center_number"],
		order_by="lft",
	):
		out.setdefault(cc.company, []).append(cc)
	return out


def get_transaction_counts(companies, filters):
	"""{company: {txn_<doctype>: count, ..., total_entries: n, _links: {txn_<doctype>: list url}}}
	One GROUP BY query per doctype."""
	out = {company: {"total_entries": 0, "_links": {}} for company in companies}
	if not companies:
		return out

	for doctype, _label, date_field in get_transaction_doctypes():
		fieldname = txn_fieldname(doctype)
		table = frappe.qb.DocType(doctype)
		query = (
			frappe.qb.from_(table)
			.select(table.company, Count("*").as_("count"))
			.where(table.company.isin(companies))
			.where(table.docstatus < 2)
			.groupby(table.company)
		)
		if filters.from_date:
			query = query.where(table[date_field] >= filters.from_date)
		if filters.to_date:
			query = query.where(table[date_field] <= filters.to_date)
		counts = dict(query.run())

		for company in companies:
			count = counts.get(company, 0)
			out[company][fieldname] = count
			out[company]["total_entries"] += count
			if count:
				out[company]["_links"][fieldname] = get_list_url(doctype, company, date_field, filters)
	return out


def get_list_url(doctype, company, date_field, filters):
	"""List view URL showing exactly the documents that were counted."""
	params = {"company": company, "docstatus": json.dumps(["!=", 2])}
	if filters.from_date and filters.to_date:
		params[date_field] = json.dumps(["Between", [filters.from_date, filters.to_date]])
	elif filters.from_date:
		params[date_field] = json.dumps([">=", filters.from_date])
	elif filters.to_date:
		params[date_field] = json.dumps(["<=", filters.to_date])
	return "/app/{0}?{1}".format(frappe.scrub(doctype).replace("_", "-"), urlencode(params))
