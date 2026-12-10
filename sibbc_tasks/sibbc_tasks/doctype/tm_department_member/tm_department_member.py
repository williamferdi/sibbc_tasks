# Copyright (c) 2026, SIBBC and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from sibbc_tasks.sibbc_tasks.doctype.tm_department.tm_department import ensure_role
from sibbc_tasks.utils import check_manage


class TMDepartmentMember(Document):
	def validate(self):
		if not self.flags.ignore_permissions:
			check_manage(self.department)
		duplicate = frappe.db.exists(
			"TM Department Member",
			{"user": self.user, "department": self.department, "name": ["!=", self.name]},
		)
		if duplicate:
			frappe.throw(
				_("{0} is already a member of {1}").format(frappe.bold(self.user), frappe.bold(self.department))
			)

	def on_update(self):
		if self.is_active:
			ensure_role(self.user, "TM Member")
