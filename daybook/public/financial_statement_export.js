(() => {
	const QueryReport = frappe.views && frappe.views.QueryReport;
	if (!QueryReport || QueryReport.prototype.has_daybook_financial_statement_export) return;

	const REPORTS = ["Profit and Loss Statement", "Balance Sheet", "Trial Balance"];
	const METHOD =
		"/api/method/daybook.daybook.financial_statement_export.export_financial_statement";
	const { get_menu_items } = QueryReport.prototype;

	Object.assign(QueryReport.prototype, {
		has_daybook_financial_statement_export: true,

		get_menu_items() {
			const items = get_menu_items.apply(this, arguments);
			if (!REPORTS.includes(this.report_name)) return items;

			items.push({
				label: __("Export to Excel"),
				action: () => this.export_financial_statement(),
				standard: true,
			});
			return items;
		},

		export_financial_statement() {
			const filters = this.get_filter_values(true);
			if (!filters) return;

			const query = $.param({
				report_name: this.report_name,
				filters: JSON.stringify(filters),
			});
			window.open(frappe.urllib.get_full_url(METHOD + "?" + query));
		},
	});
})();
