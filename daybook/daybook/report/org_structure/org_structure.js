// Copyright (c) 2026, Daybook and contributors
// For license information, please see license.txt

frappe.query_reports["Org Structure"] = {
	filters: [
		{
			fieldname: "company",
			label: __("Company"),
			fieldtype: "MultiSelectList",
			options: "Company",
			get_data: (txt) => frappe.db.get_link_options("Company", txt),
		},
		{
			fieldname: "segment",
			label: __("Segment"),
			fieldtype: "Link",
			options: "Segment",
		},
		{
			fieldname: "project",
			label: __("Project"),
			fieldtype: "Link",
			options: "Project",
		},
		{
			fieldname: "plant",
			label: __("Plant"),
			fieldtype: "Link",
			options: "Plant",
		},
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
		},
		{
			fieldname: "to_date",
			label: __("To Date"),
			fieldtype: "Date",
		},
		{
			fieldname: "include_disabled_cost_centres",
			label: __("Include Disabled Cost Centres"),
			fieldtype: "Check",
		},
	],

	// Project Name -> Project form, Cost Centre Code -> Cost Center form,
	// transaction counts -> that doctype's list filtered by company (+ dates).
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (!data) return value;

		const links = { project_name: ["Project", "project"], cost_centre_code: ["Cost Center", "cost_center"] };
		const link = links[column.fieldname];
		let url = null;
		if (link && data[link[1]]) {
			url = frappe.utils.get_form_link(link[0], data[link[1]]);
		} else if (data._links && data._links[column.fieldname]) {
			url = data._links[column.fieldname];
		}
		if (url && value) {
			value = `<a href="${url}" style="text-decoration: underline;">${value}</a>`;
		}
		return value;
	},
};
