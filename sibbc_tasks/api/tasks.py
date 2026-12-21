import json

import frappe
from frappe import _
from frappe.utils import add_days, cint, escape_html, getdate, now_datetime, nowdate

from sibbc_tasks.sibbc_tasks.doctype.tm_task.tm_task import (
	MANAGER_ONLY,
	TRANSITIONS,
	can_delete_task,
	delete_block_reason,
)
from sibbc_tasks.utils import (
	CLOSED_STATUSES,
	assignable_users,
	can_manage,
	check_manage,
	get_settings,
	member_departments,
)

TASK_FIELDS = [
	"name",
	"title",
	"status",
	"priority",
	"department",
	"assigned_to",
	"assigned_to_name",
	"assigned_by",
	"owner",
	"start_date",
	"due_date",
	"completed_on",
	"is_overdue",
	"requires_review",
	"review_rating",
	"recurrence",
	"modified",
]

EDITABLE_FIELDS = (
	"title",
	"description",
	"department",
	"assigned_to",
	"priority",
	"start_date",
	"due_date",
	"requires_review",
	"recurrence",
	"parent_task",
)

PRIORITY_ORDER = {"Urgent": 0, "High": 1, "Medium": 2, "Low": 3}


def _parse(data):
	if isinstance(data, str):
		data = json.loads(data or "{}")
	return frappe._dict(data or {})


def _sort_key(t):
	return (
		getdate(t.due_date) if t.due_date else getdate("2999-12-31"),
		PRIORITY_ORDER.get(t.priority, 9),
		t.name,
	)


def _decorate(tasks):
	"""Add checklist progress + comment count to a list of task dicts."""
	if not tasks:
		return tasks
	names = [t.name for t in tasks]
	progress = {
		r.parent: r
		for r in frappe.db.sql(
			"""select parent, count(*) as total, sum(is_done) as done
			from `tabTM Task Checklist Item`
			where parenttype = 'TM Task' and parent in %s group by parent""",
			(names,),
			as_dict=True,
		)
	}
	comments = dict(
		frappe.db.sql(
			"""select reference_name, count(*) from `tabComment`
			where reference_doctype = 'TM Task' and comment_type = 'Comment'
			and reference_name in %s group by reference_name""",
			(names,),
		)
	)
	today = getdate(nowdate())
	for t in tasks:
		p = progress.get(t.name)
		t.checklist_total = cint(p.total) if p else 0
		t.checklist_done = cint(p.done) if p else 0
		t.comment_count = cint(comments.get(t.name))
		t.is_overdue = int(
			bool(t.due_date) and t.status not in CLOSED_STATUSES and getdate(t.due_date) < today
		)
	return tasks


@frappe.whitelist()
def get_my_tasks(view="active"):
	user = frappe.session.user
	today = getdate(nowdate())
	filters = {"assigned_to": user}
	open_filter = ["not in", CLOSED_STATUSES]
	limit = 500
	if view == "today":
		filters.update({"status": open_filter, "due_date": ["<=", today]})
	elif view == "week":
		filters.update({"status": open_filter, "due_date": ["between", [today, add_days(today, 7)]]})
	elif view == "overdue":
		filters.update({"status": open_filter, "due_date": ["<", today]})
	elif view == "review":
		filters.update({"status": "Submitted for Review"})
	elif view == "done":
		filters.update({"status": "Completed"})
		limit = 100
	elif view == "created":
		filters = {"assigned_by": user, "assigned_to": ["!=", user], "status": open_filter}
	else:  # active
		filters.update({"status": open_filter})

	tasks = frappe.get_list(
		"TM Task", filters=filters, fields=TASK_FIELDS, limit_page_length=limit, order_by="modified desc"
	)
	if view != "done":
		tasks.sort(key=_sort_key)
	return _decorate(tasks)


@frappe.whitelist()
def get_my_counts():
	user = frappe.session.user
	today = getdate(nowdate())
	base = {"assigned_to": user, "status": ["not in", CLOSED_STATUSES]}
	counts = {
		"active": frappe.db.count("TM Task", base),
		"today": frappe.db.count("TM Task", {**base, "due_date": ["<=", today]}),
		"overdue": frappe.db.count("TM Task", {**base, "due_date": ["<", today]}),
		"review": frappe.db.count("TM Task", {"assigned_to": user, "status": "Submitted for Review"}),
	}
	from sibbc_tasks.utils import manageable_departments

	depts = manageable_departments(user)
	counts["to_review"] = (
		frappe.db.count("TM Task", {"department": ["in", depts], "status": "Submitted for Review"})
		if depts
		else 0
	)
	return counts


@frappe.whitelist()
def get_department_tasks(department, assigned_to=None, priority=None, search=None):
	check_manage(department)
	filters = [
		["department", "=", department],
		["status", "!=", "Cancelled"],
	]
	if assigned_to:
		filters.append(["assigned_to", "=", assigned_to])
	if priority:
		filters.append(["priority", "=", priority])
	if search:
		filters.append(["title", "like", f"%{search}%"])
	tasks = frappe.get_all("TM Task", filters=filters, fields=TASK_FIELDS, limit_page_length=1000)
	# keep the board light: only recently completed tasks
	recent = getdate(add_days(nowdate(), -30))
	tasks = [
		t
		for t in tasks
		if t.status != "Completed" or (t.completed_on and getdate(t.completed_on) >= recent)
	]
	tasks.sort(key=_sort_key)
	return _decorate(tasks)


def _allowed_statuses(doc, user):
	manager = can_manage(doc.department, user)
	if not (manager or user in (doc.assigned_to, doc.owner)):
		return []
	out = []
	for target in TRANSITIONS.get(doc.status, ()):
		if (doc.status, target) in MANAGER_ONLY and not manager:
			continue
		if doc.status == "Submitted for Review" and target in ("Completed", "Changes Requested"):
			continue  # handled by the review dialog
		if target == "Cancelled" and not manager and doc.owner != user:
			continue
		if target == "Completed" and cint(doc.requires_review) and not manager:
			continue
		if target == "Submitted for Review" and not cint(doc.requires_review):
			continue
		if target == "In Progress" and doc.status == "Submitted for Review" and not (
			manager or user == doc.assigned_to
		):
			continue
		out.append(target)
	order = ["In Progress", "Submitted for Review", "Completed", "Open", "Cancelled"]
	return sorted(out, key=lambda s: order.index(s) if s in order else 99)


@frappe.whitelist()
def get_task(name):
	doc = frappe.get_doc("TM Task", name)
	doc.check_permission("read")
	user = frappe.session.user
	data = doc.as_dict()
	data.department_color = frappe.db.get_value("TM Department", doc.department, "color")
	data.assigned_by_name = frappe.utils.get_fullname(doc.assigned_by) if doc.assigned_by else None

	comments = frappe.get_all(
		"Comment",
		filters={"reference_doctype": "TM Task", "reference_name": name, "comment_type": "Comment"},
		fields=["name", "content", "comment_email", "creation"],
		order_by="creation asc",
	)
	for c in comments:
		c.by_name = frappe.utils.get_fullname(c.comment_email)
		c.can_delete = c.comment_email == user
	data.comments = comments

	data.attachments = frappe.get_all(
		"File",
		filters={"attached_to_doctype": "TM Task", "attached_to_name": name},
		fields=["name", "file_name", "file_url", "is_private", "creation", "owner"],
		order_by="creation asc",
	)
	data.reviews = frappe.get_all(
		"TM Task Review Log",
		filters={"task": name},
		fields=["name", "reviewer", "action", "rating", "remarks", "reviewed_on"],
		order_by="reviewed_on desc",
	)
	for r in data.reviews:
		r.reviewer_name = frappe.utils.get_fullname(r.reviewer)

	manager = can_manage(doc.department, user)
	data.perms = {
		"is_manager": manager,
		"is_assignee": user == doc.assigned_to,
		"can_edit": manager or doc.owner == user,
		"can_edit_checklist": manager or user in (doc.assigned_to, doc.owner),
		"can_review": manager and doc.status == "Submitted for Review",
		"can_delete": can_delete_task(doc, user),
		"statuses": _allowed_statuses(doc, user),
	}
	return data


@frappe.whitelist()
def create_task(data):
	data = _parse(data)
	department = data.get("department")
	manager = can_manage(department)
	if not manager:
		if department not in member_departments():
			frappe.throw(_("You are not a member of this department"), frappe.PermissionError)
		data.assigned_to = frappe.session.user

	doc = frappe.new_doc("TM Task")
	for field in EDITABLE_FIELDS:
		if data.get(field) is not None and data.get(field) != "":
			doc.set(field, data.get(field))
	if data.get("requires_review") is None:
		doc.requires_review = cint(get_settings().require_review_by_default)
	for item in data.get("checklist") or []:
		text = (item.get("item") if isinstance(item, dict) else item or "").strip()
		if text:
			doc.append("checklist", {"item": text})
	doc.insert()
	return doc.name


@frappe.whitelist()
def update_task(name, data):
	data = _parse(data)
	doc = frappe.get_doc("TM Task", name)
	doc.check_permission("write")
	for field in EDITABLE_FIELDS:
		if field in data:
			doc.set(field, data.get(field) or (None if field != "title" else doc.title))
	doc.save()
	return get_task(name)


@frappe.whitelist()
def set_status(name, status):
	doc = frappe.get_doc("TM Task", name)
	doc.check_permission("write")
	if status not in _allowed_statuses(doc, frappe.session.user):
		frappe.throw(_("You cannot move this task to {0}").format(_(status)))
	doc.status = status
	doc.save()
	return get_task(name)


@frappe.whitelist()
def delete_task(name):
	doc = frappe.get_doc("TM Task", name)
	doc.check_permission("read")
	reason = delete_block_reason(doc)
	if reason:
		frappe.throw(reason, frappe.PermissionError)
	# rules checked above; members have no Desk delete right, so skip the role check
	frappe.delete_doc("TM Task", name, ignore_permissions=True)
	return "ok"


# ---------------------------------------------------------------- checklist


def _checklist_doc(name):
	doc = frappe.get_doc("TM Task", name)
	user = frappe.session.user
	if not (can_manage(doc.department) or user in (doc.assigned_to, doc.owner)):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return doc


@frappe.whitelist()
def add_checklist_item(name, item):
	item = (item or "").strip()
	if not item:
		frappe.throw(_("Checklist item cannot be empty"))
	doc = _checklist_doc(name)
	doc.append("checklist", {"item": item[:140]})
	doc.save()
	return get_task(name)


@frappe.whitelist()
def toggle_checklist_item(name, row, is_done):
	doc = _checklist_doc(name)
	for r in doc.checklist:
		if r.name == row:
			r.is_done = cint(is_done)
			r.done_by = frappe.session.user if r.is_done else None
			r.done_on = now_datetime() if r.is_done else None
			break
	else:
		frappe.throw(_("Checklist item not found"))
	doc.save()
	return get_task(name)


@frappe.whitelist()
def delete_checklist_item(name, row):
	doc = _checklist_doc(name)
	doc.checklist = [r for r in doc.checklist if r.name != row]
	for i, r in enumerate(doc.checklist, start=1):
		r.idx = i
	doc.save()
	return get_task(name)


# ---------------------------------------------------------------- comments & files


@frappe.whitelist()
def add_comment(name, content):
	content = (content or "").strip()
	if not content:
		frappe.throw(_("Comment cannot be empty"))
	doc = frappe.get_doc("TM Task", name)
	doc.check_permission("read")
	doc.add_comment("Comment", escape_html(content).replace("\n", "<br>"))
	doc.publish_update()
	return get_task(name)


@frappe.whitelist()
def delete_comment(name, comment):
	doc = frappe.get_doc("TM Task", name)
	doc.check_permission("read")
	owner = frappe.db.get_value(
		"Comment", {"name": comment, "reference_doctype": "TM Task", "reference_name": name}, "comment_email"
	)
	if owner != frappe.session.user:
		frappe.throw(_("You can only delete your own comments"), frappe.PermissionError)
	frappe.delete_doc("Comment", comment, ignore_permissions=True)
	return get_task(name)


@frappe.whitelist()
def remove_attachment(name, file):
	doc = frappe.get_doc("TM Task", name)
	doc.check_permission("write")
	f = frappe.db.get_value(
		"File", {"name": file, "attached_to_doctype": "TM Task", "attached_to_name": name}, "owner"
	)
	if not f:
		frappe.throw(_("File not found"))
	if f != frappe.session.user and not can_manage(doc.department):
		frappe.throw(_("You can only remove files you uploaded"), frappe.PermissionError)
	frappe.delete_doc("File", file, ignore_permissions=True)
	return get_task(name)


@frappe.whitelist()
def get_assignable_users(department):
	if can_manage(department):
		users = assignable_users(department)
	elif department in member_departments():
		users = [frappe.session.user]
	else:
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return [{"value": u, "label": frappe.utils.get_fullname(u)} for u in users]
