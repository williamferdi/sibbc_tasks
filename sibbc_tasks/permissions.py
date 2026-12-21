"""Department scoped permissions for the app's own DocTypes.

Rules
- TM Admin / System Manager / Administrator: everything.
- Department head or deputy: everything inside the departments they head.
- Member: tasks assigned to or created by them, their own reviews,
  and read access to departments / teammates where they are a member.
"""

import frappe

from sibbc_tasks.utils import (
	headed_departments,
	is_tm_admin,
	member_departments,
	sql_in,
	visible_departments,
)


def has_app_permission():
	user = frappe.session.user
	if user == "Guest":
		return False
	return bool(is_tm_admin(user) or headed_departments(user) or member_departments(user))


# ---------------------------------------------------------------- list queries


def task_query(user=None):
	user = user or frappe.session.user
	if is_tm_admin(user):
		return ""
	u = frappe.db.escape(user)
	return (
		f"(`tabTM Task`.department in {sql_in(headed_departments(user))}"
		f" or `tabTM Task`.assigned_to = {u} or `tabTM Task`.owner = {u})"
	)


def department_query(user=None):
	user = user or frappe.session.user
	if is_tm_admin(user):
		return ""
	return f"`tabTM Department`.name in {sql_in(visible_departments(user))}"


def department_member_query(user=None):
	user = user or frappe.session.user
	if is_tm_admin(user):
		return ""
	return f"`tabTM Department Member`.department in {sql_in(visible_departments(user))}"


def review_log_query(user=None):
	user = user or frappe.session.user
	if is_tm_admin(user):
		return ""
	return (
		f"(`tabTM Task Review Log`.department in {sql_in(headed_departments(user))}"
		f" or `tabTM Task Review Log`.member = {frappe.db.escape(user)})"
	)


def performance_review_query(user=None):
	user = user or frappe.session.user
	if is_tm_admin(user):
		return ""
	return (
		f"(`tabTM Performance Review`.department in {sql_in(headed_departments(user))}"
		f" or `tabTM Performance Review`.member = {frappe.db.escape(user)})"
	)


# ---------------------------------------------------------------- document checks


def task_has_permission(doc, ptype=None, user=None):
	user = user or frappe.session.user
	if is_tm_admin(user):
		return True
	if doc.department and doc.department in headed_departments(user):
		return True
	if ptype == "create":
		# department is validated in the controller (member of department + setting)
		return not doc.department or doc.department in member_departments(user)
	if ptype == "delete":
		from sibbc_tasks.sibbc_tasks.doctype.tm_task.tm_task import can_delete_task

		return can_delete_task(doc, user)
	if ptype in ("cancel", "submit", "amend", "share"):
		return False
	return user in (doc.assigned_to, doc.owner)


def department_has_permission(doc, ptype=None, user=None):
	user = user or frappe.session.user
	if is_tm_admin(user):
		return True
	if ptype in ("read", "print", "email", "report", None):
		return doc.name in visible_departments(user)
	if ptype == "write":
		return doc.name in headed_departments(user)
	return False


def department_member_has_permission(doc, ptype=None, user=None):
	user = user or frappe.session.user
	if is_tm_admin(user):
		return True
	if doc.department in headed_departments(user):
		return True
	if ptype in ("read", "print", "email", "report", None):
		return doc.department in member_departments(user)
	return False


def review_log_has_permission(doc, ptype=None, user=None):
	user = user or frappe.session.user
	if is_tm_admin(user):
		return True
	if doc.department in headed_departments(user):
		return True
	return ptype in ("read", "print", "report", None) and doc.member == user


def performance_review_has_permission(doc, ptype=None, user=None):
	user = user or frappe.session.user
	if is_tm_admin(user):
		return True
	if doc.department and doc.department in headed_departments(user):
		return True
	if ptype == "create":
		return not doc.department
	return ptype in ("read", "print", "report", None) and doc.member == user
