frappe.query_reports["TM Member Performance"] = {
	filters: [
		{ fieldname: "department", label: __("Department"), fieldtype: "Link", options: "TM Department" },
		{ fieldname: "from_date", label: __("From Date"), fieldtype: "Date", reqd: 1, default: frappe.datetime.month_start() },
		{ fieldname: "to_date", label: __("To Date"), fieldtype: "Date", reqd: 1, default: frappe.datetime.month_end() },
	],
};
