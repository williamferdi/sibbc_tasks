# Copyright (c) 2026, SIBBC and contributors
# For license information, please see license.txt

import frappe
from frappe import _

from sibbc_tasks.utils import check_manage, get_member_stats, manageable_departments


def execute(filters=None):
	filters = frappe._dict(filters or {})
	if filters.department:
		check_manage(filters.department)
		departments = [filters.department]
	else:
		departments = manageable_departments()

	columns = [
		{"fieldname": "department", "label": _("Department"), "fieldtype": "Link", "options": "TM Department", "width": 160},
		{"fieldname": "member", "label": _("Member"), "fieldtype": "Link", "options": "User", "width": 200},
		{"fieldname": "member_name", "label": _("Name"), "fieldtype": "Data", "width": 160},
		{"fieldname": "tasks_assigned", "label": _("Assigned"), "fieldtype": "Int", "width": 90},
		{"fieldname": "tasks_completed", "label": _("Completed"), "fieldtype": "Int", "width": 100},
		{"fieldname": "completed_on_time", "label": _("On Time"), "fieldtype": "Int", "width": 90},
		{"fieldname": "on_time_percent", "label": _("On-time %"), "fieldtype": "Percent", "width": 100},
		{"fieldname": "overdue_tasks", "label": _("Overdue"), "fieldtype": "Int", "width": 90},
		{"fieldname": "avg_task_rating", "label": _("Avg Rating"), "fieldtype": "Float", "precision": 2, "width": 100},
	]
	data = []
	for dept in departments:
		members = frappe.get_all(
			"TM Department Member",
			filters={"department": dept, "is_active": 1},
			fields=["user", "full_name"],
			order_by="full_name asc",
		)
		for m in members:
			row = {"department": dept, "member": m.user, "member_name": m.full_name}
			row.update(get_member_stats(m.user, dept, filters.from_date, filters.to_date))
			data.append(row)
	return columns, data
