"""Shared helpers: who manages which department, settings, member statistics."""

import frappe
from frappe.utils import cint, flt, get_url, getdate, nowdate
from frappe.utils.caching import request_cache

ADMIN_ROLES = {"System Manager", "TM Admin"}
CLOSED_STATUSES = ("Completed", "Cancelled")


def current_user(user=None):
	return user or frappe.session.user


@request_cache
def is_tm_admin(user=None):
	user = current_user(user)
	if user == "Administrator":
		return True
	return bool(ADMIN_ROLES.intersection(frappe.get_roles(user)))


@request_cache
def headed_departments(user=None):
	"""Active departments where the user is head or deputy head."""
	user = current_user(user)
	heads = frappe.get_all("TM Department", filters={"head": user, "is_active": 1}, pluck="name")
	deputies = frappe.db.sql_list(
		"""select d.name from `tabTM Department Deputy` dd
		join `tabTM Department` d on d.name = dd.parent
		where dd.parenttype = 'TM Department' and dd.user = %s and d.is_active = 1""",
		user,
	)
	return sorted(set(heads) | set(deputies))


@request_cache
def member_departments(user=None):
	"""Active departments where the user is an active member."""
	user = current_user(user)
	return sorted(
		set(
			frappe.get_all(
				"TM Department Member",
				filters={"user": user, "is_active": 1},
				pluck="department",
			)
		)
	)


def manageable_departments(user=None):
	if is_tm_admin(user):
		return frappe.get_all("TM Department", filters={"is_active": 1}, pluck="name", order_by="name")
	return headed_departments(user)


def visible_departments(user=None):
	return sorted(set(headed_departments(user)) | set(member_departments(user)))


def can_manage(department, user=None):
	if not department:
		return False
	return is_tm_admin(user) or department in headed_departments(user)


def check_manage(department, user=None):
	if not can_manage(department, user):
		frappe.throw(
			frappe._("You are not a head of department {0}").format(frappe.bold(department or "-")),
			frappe.PermissionError,
		)


def department_heads(department):
	"""Head and deputies of a department."""
	if not department:
		return []
	head = frappe.db.get_value("TM Department", department, "head")
	deputies = frappe.get_all(
		"TM Department Deputy",
		filters={"parent": department, "parenttype": "TM Department"},
		pluck="user",
	)
	return [u for u in dict.fromkeys([head, *deputies]) if u]


def assignable_users(department):
	"""Users that may receive tasks in a department (active members, head, deputies)."""
	members = frappe.get_all(
		"TM Department Member",
		filters={"department": department, "is_active": 1},
		pluck="user",
	)
	return list(dict.fromkeys([*members, *department_heads(department)]))


def get_settings():
	return frappe.get_cached_doc("TM Settings")


def portal_url(path=""):
	return get_url("/tasks" + (("/" + path.lstrip("/")) if path else ""))


def sql_in(values):
	"""Escaped tuple for SQL IN clauses; never empty."""
	values = list(values) or [""]
	return "(" + ", ".join(frappe.db.escape(v) for v in values) + ")"


def get_member_stats(member, department, period_from, period_to):
	"""Task statistics for a member for tasks due within a period."""
	rows = frappe.get_all(
		"TM Task",
		filters={
			"assigned_to": member,
			"department": department,
			"status": ["!=", "Cancelled"],
			"due_date": ["between", [period_from, period_to]],
		},
		fields=["status", "due_date", "completed_on", "review_rating"],
	)
	today = getdate(nowdate())
	assigned = len(rows)
	completed = [r for r in rows if r.status == "Completed"]
	on_time = [r for r in completed if r.completed_on and getdate(r.completed_on) <= getdate(r.due_date)]
	overdue = [r for r in rows if r.status != "Completed" and getdate(r.due_date) < today]
	ratings = [cint(r.review_rating) for r in rows if cint(r.review_rating) > 0]
	return {
		"tasks_assigned": assigned,
		"tasks_completed": len(completed),
		"completed_on_time": len(on_time),
		"on_time_percent": flt(len(on_time) * 100.0 / len(completed), 1) if completed else 0,
		"overdue_tasks": len(overdue),
		"avg_task_rating": flt(sum(ratings) / len(ratings), 2) if ratings else 0,
	}
