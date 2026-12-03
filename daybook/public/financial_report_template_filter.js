(() => {
	const QueryReport = frappe.views && frappe.views.QueryReport;
	if (!QueryReport || QueryReport.prototype.has_daybook_report_type_filter) return;

	const REPORT_NAME = "Custom Financial Statement";
	const REPORT_TYPES = [
		"Profit and Loss Statement",
		"Balance Sheet",
		"Cash Flow",
		"Custom Financial Statement",
	];
	const { get_report_settings } = QueryReport.prototype;

	Object.assign(QueryReport.prototype, {
		has_daybook_report_type_filter: true,

		get_report_settings() {
			return get_report_settings.apply(this, arguments).then(() => {
				if (this.report_name === REPORT_NAME) add_report_type_filter(this.report_settings);
			});
		},
	});

	function add_report_type_filter(settings) {
		const filters = settings.filters || [];
		const template_filter = filters.find((filter) => filter.fieldname === "report_template");
		if (!template_filter || filters.some((filter) => filter.fieldname === "report_type")) return;

		filters.splice(filters.indexOf(template_filter), 0, {
			fieldname: "report_type",
			label: __("Report"),
			fieldtype: "Select",
			options: [
				{ value: "", label: "" },
				...REPORT_TYPES.map((value) => ({ value, label: __(value) })),
			],
			on_change: (report) => report.set_filter_value("report_template", ""),
		});

		template_filter.get_query = () => {
			const report_type = frappe.query_report.get_filter_value("report_type");
			return { filters: { disabled: 0, ...(report_type && { report_type }) } };
		};
	}
})();
