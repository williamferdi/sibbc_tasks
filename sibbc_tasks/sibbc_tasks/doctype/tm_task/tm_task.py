# Copyright (c) 2026, SIBBC and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, add_months, cint, getdate, now_datetime, nowdate

from sibbc_tasks import notifications
from sibbc_tasks.utils import (
	CLOSED_STATUSES,
	assignable_users,
	can_manage,
	get_settings,
	is_tm_admin,
	member_departments,
)

# who may delete a task, and in which status
DELETABLE_BY_MANAGER = ("Open", "Cancelled")
DELETABLE_BY_CREATOR = ("Open", "In Progress", "Cancelled")


def delete_block_reason(doc, user=None):
	"""None if `user` may delete the task, otherwise a message saying why not."""
	user = user or frappe.session.user
	if can_manage(doc.department, user) and doc.status in DELETABLE_BY_MANAGER:
		return None
	if doc.owner == user and cint(get_settings().allow_member_task_deletion):
		if doc.status in DELETABLE_BY_CREATOR:
			return None
		return _("You can delete your own task only while it is Open, In Progress or Cancelled.")
	if can_manage(doc.department, user):
		return _("Only Open or Cancelled tasks can be deleted. Cancel it first.")
	return _("You can only delete tasks you created yourself.")


def can_delete_task(doc, user=None):
	return delete_block_reason(doc, user) is None

# allowed status moves: from -> {to}
TRANSITIONS = {
	"Open": {"In Progress", "Submitted for Review", "Completed", "Cancelled"},
	"In Progress": {"Open", "Submitted for Review", "Completed", "Cancelled"},
	"Changes Requested": {"In Progress", "Submitted for Review", "Cancelled"},
	"Submitted for Review": {"In Progress", "Completed", "Changes Requested", "Cancelled"},
	"Completed": {"In Progress"},
	"Cancelled": {"Open"},
}

# moves only a head / deputy / admin may make
MANAGER_ONLY = {
	("Submitted for Review", "Completed"),
	("Submitted for Review", "Changes Requested"),
	("Completed", "In Progress"),
	("Cancelled", "Open"),
}

# fields an assignee (who is not the creator or a head) may not change
PROTECTED_FIELDS = ("title", "department", "assigned_to", "due_date", "priority", "requires_review", "recurrence")

RECURRENCE_STEP = {
	"Daily": lambda d: add_days(d, 1),
	"Weekly": lambda d: add_days(d, 7),
	"Monthly": lambda d: add_months(d, 1),
}


class TMTask(Document):
	def before_insert(self):
		if not self.assigned_by:
			self.assigned_by = frappe.session.user

	def validate(self):
		self.flags.is_manager = self.flags.ignore_permissions or can_manage(self.department)
		self.validate_department()
		self.validate_assignee()
		self.validate_dates()
		self.validate_field_changes()
		self.validate_status_change()
		self.set_completion()
		self.set_overdue()
		self.set_next_recurrence()

	# ---------------------------------------------------------------- validation

	def validate_department(self):
		if not frappe.db.get_value("TM Department", self.department, "is_active"):
			frappe.throw(_("Department {0} is not active").format(self.department))
		if self.is_new() and not self.flags.is_manager:
			if self.department not in member_departments():
				frappe.throw(_("You can only create tasks in your own department"), frappe.PermissionError)
			if not cint(get_settings().allow_member_task_creation):
				frappe.throw(_("Only department heads can create tasks"), frappe.PermissionError)
			if self.assigned_to != frappe.session.user:
				frappe.throw(_("You can only create tasks for yourself"), frappe.PermissionError)

	def validate_assignee(self):
		if self.assigned_to not in assignable_users(self.department):
			frappe.throw(
				_("{0} is not an active member of {1}").format(
					frappe.bold(self.assigned_to), frappe.bold(self.department)
				)
			)

	def validate_dates(self):
		if self.start_date and self.due_date and getdate(self.due_date) < getdate(self.start_date):
			frappe.throw(_("Due date cannot be before start date"))
		if self.recurrence and self.recurrence != "None" and not self.start_date:
			self.start_date = nowdate()

	def validate_field_changes(self):
		if self.is_new() or self.flags.is_manager:
			return
		if self.owner == frappe.session.user:
			# members may edit tasks they created for themselves, but not move them elsewhere
			protected = ("department", "assigned_to")
		else:
			protected = PROTECTED_FIELDS
		before = self.get_doc_before_save()
		for field in protected:
			if before and str(before.get(field) or "") != str(self.get(field) or ""):
				frappe.throw(
					_("Only the department head can change {0}").format(_(self.meta.get_label(field))),
					frappe.PermissionError,
				)

	def validate_status_change(self):
		before = self.get_doc_before_save()
		old = before.status if before else None
		if self.is_new():
			if self.status not in ("Open", "In Progress"):
				self.status = "Open"
			return
		if old == self.status:
			return
		if self.status not in TRANSITIONS.get(old, set()):
			frappe.throw(_("Cannot change status from {0} to {1}").format(_(old), _(self.status)))
		if (old, self.status) in MANAGER_ONLY and not self.flags.is_manager:
			frappe.throw(_("Only the department head can do this"), frappe.PermissionError)
		if self.status == "Cancelled" and not self.flags.is_manager and self.owner != frappe.session.user:
			frappe.throw(_("Only the department head can cancel this task"), frappe.PermissionError)
		if self.status == "Completed" and cint(self.requires_review) and not self.flags.is_manager:
			frappe.throw(_("This task needs review. Please use 'Submit for Review'."))

	def set_completion(self):
		if self.status == "Completed":
			self.completed_on = self.completed_on or now_datetime()
		else:
			self.completed_on = None

	def set_overdue(self):
		self.is_overdue = int(
			bool(self.due_date)
			and self.status not in CLOSED_STATUSES
			and getdate(self.due_date) < getdate(nowdate())
		)

	def set_next_recurrence(self):
		step = RECURRENCE_STEP.get(self.recurrence or "None")
		if not step:
			self.next_recurrence_date = None
		elif not self.next_recurrence_date:
			self.next_recurrence_date = step(getdate(self.start_date or nowdate()))

	# ---------------------------------------------------------------- events

	def on_trash(self):
		if not (self.flags.ignore_permissions or is_tm_admin()):
			reason = delete_block_reason(self)
			if reason:
				frappe.throw(reason, frappe.PermissionError)
		# review history belongs to the task; remove it so the delete isn't blocked by links
		for log in frappe.get_all("TM Task Review Log", filters={"task": self.name}, pluck="name"):
			frappe.delete_doc("TM Task Review Log", log, ignore_permissions=True, force=True)

	def after_insert(self):
		if self.assigned_to != frappe.session.user:
			notifications.task_assigned(self)
		self.publish_update()

	def on_update(self):
		if self.flags.in_insert:
			return
		before = self.get_doc_before_save()
		if not before:
			return
		if before.assigned_to != self.assigned_to:
			notifications.task_assigned(self)
		if before.status != self.status:
			self.on_status_change(before.status)
		self.publish_update()

	def on_status_change(self, old):
		if self.status == "Submitted for Review":
			notifications.task_submitted(self)
		elif old == "Submitted for Review" and self.status in ("Completed", "Changes Requested"):
			self.log_review(self.status)
		elif frappe.session.user != self.assigned_to:
			notifications.task_status_changed(self, old)

	def log_review(self, status):
		action = "Approved" if status == "Completed" else "Changes Requested"
		frappe.get_doc(
			{
				"doctype": "TM Task Review Log",
				"task": self.name,
				"department": self.department,
				"member": self.assigned_to,
				"reviewer": frappe.session.user,
				"action": action,
				"rating": cint(self.review_rating) if action == "Approved" else 0,
				"remarks": self.review_remarks,
				"reviewed_on": now_datetime(),
			}
		).insert(ignore_permissions=True)
		notifications.task_reviewed(self, action, self.review_remarks)

	def publish_update(self):
		from sibbc_tasks.utils import department_heads

		for user in {self.assigned_to, *department_heads(self.department)}:
			if user:
				frappe.publish_realtime(
					"tm_task_update",
					{"name": self.name, "department": self.department},
					user=user,
					after_commit=True,
				)
