# Copyright (c) 2026, SIBBC and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from sibbc_tasks.utils import is_tm_admin


def ensure_role(user, role):
	"""Add one of this app's roles to a user (never removes or changes anything else)."""
	if not user or user in ("Administrator", "Guest"):
		return
	if role in frappe.get_roles(user):
		return
	user_doc = frappe.get_doc("User", user)
	user_doc.flags.ignore_permissions = True
	user_doc.add_roles(role)


class TMDepartment(Document):
	def validate(self):
		before = self.get_doc_before_save()
		if not is_tm_admin() and not self.flags.ignore_permissions:
			if self.is_new():
				frappe.throw(_("Only a Task Admin can create departments"), frappe.PermissionError)
			if before and before.head != self.head:
				frappe.throw(_("Only a Task Admin can change the department head"), frappe.PermissionError)
		seen = set()
		for row in self.deputies:
			if row.user == self.head or row.user in seen:
				frappe.throw(_("Row {0}: {1} is listed twice").format(row.idx, row.user))
			seen.add(row.user)

	def on_update(self):
		for user in [self.head, *[d.user for d in self.deputies]]:
			ensure_role(user, "TM Department Head")
