# Copyright (c) 2026, SIBBC and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import date_diff, nowdate

from sibbc_tasks.utils import CLOSED_STATUSES, check_manage, manageable_departments


def execute(filters=None):
	filters = frappe._dict(filters or {})
	if filters.department:
		check_manage(filters.department)
		departments = [filters.department]
	else:
		departments = manageable_departments()

	columns = [
		{"fieldname": "name", "label": _("Task"), "fieldtype": "Link", "options": "TM Task", "width": 110},
		{"fieldname": "title", "label": _("Title"), "fieldtype": "Data", "width": 260},
		{"fieldname": "department", "label": _("Department"), "fieldtype": "Link", "options": "TM Department", "width": 150},
		{"fieldname": "assigned_to_name", "label": _("Assigned To"), "fieldtype": "Data", "width": 160},
		{"fieldname": "priority", "label": _("Priority"), "fieldtype": "Data", "width": 90},
		{"fieldname": "status", "label": _("Status"), "fieldtype": "Data", "width": 140},
		{"fieldname": "due_date", "label": _("Due Date"), "fieldtype": "Date", "width": 100},
		{"fieldname": "days_overdue", "label": _("Days Overdue"), "fieldtype": "Int", "width": 110},
	]
	if not departments:
		return columns, []
	task_filters = {
		"department": ["in", departments],
		"status": ["not in", CLOSED_STATUSES],
		"due_date": ["<", nowdate()],
	}
	if filters.assigned_to:
		task_filters["assigned_to"] = filters.assigned_to
	data = frappe.get_all(
		"TM Task",
		filters=task_filters,
		fields=["name", "title", "department", "assigned_to_name", "priority", "status", "due_date"],
		order_by="due_date asc",
	)
	today = nowdate()
	for row in data:
		row.days_overdue = date_diff(today, row.due_date)
	return columns, data
