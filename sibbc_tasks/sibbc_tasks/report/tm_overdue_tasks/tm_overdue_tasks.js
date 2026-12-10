frappe.query_reports["TM Overdue Tasks"] = {
	filters: [
		{ fieldname: "department", label: __("Department"), fieldtype: "Link", options: "TM Department" },
		{ fieldname: "assigned_to", label: __("Assigned To"), fieldtype: "Link", options: "User" },
	],
};
