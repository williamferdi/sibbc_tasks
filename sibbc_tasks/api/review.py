import json

import frappe
from frappe import _
from frappe.utils import cint, now_datetime

from sibbc_tasks.api.tasks import TASK_FIELDS, _decorate, get_task
from sibbc_tasks.utils import (
	assignable_users,
	can_manage,
	check_manage,
	get_member_stats,
	manageable_departments,
)

# ---------------------------------------------------------------- task review


@frappe.whitelist()
def get_review_queue(department=None):
	depts = manageable_departments()
	if department:
		check_manage(department)
		depts = [department]
	if not depts:
		return []
	tasks = frappe.get_all(
		"TM Task",
		filters={"department": ["in", depts], "status": "Submitted for Review"},
		fields=TASK_FIELDS,
		order_by="modified asc",
	)
	return _decorate(tasks)


@frappe.whitelist()
def review_task(name, action, rating=None, remarks=None):
	"""action: 'approve' or 'changes'."""
	doc = frappe.get_doc("TM Task", name)
	check_manage(doc.department)
	if doc.status != "Submitted for Review":
		frappe.throw(_("This task is not waiting for review"))
	remarks = (remarks or "").strip()
	if action == "approve":
		rating = cint(rating)
		if not 1 <= rating <= 5:
			frappe.throw(_("Please give a rating from 1 to 5 stars"))
		doc.status = "Completed"
		doc.review_rating = rating
	elif action == "changes":
		if not remarks:
			frappe.throw(_("Please tell the member what needs to change"))
		doc.status = "Changes Requested"
	else:
		frappe.throw(_("Unknown review action"))
	doc.review_remarks = remarks or None
	doc.reviewed_by = frappe.session.user
	doc.reviewed_on = now_datetime()
	doc.review_rounds = cint(doc.review_rounds) + 1
	doc.save()
	return get_task(name)


# ---------------------------------------------------------------- performance review

REVIEW_LIST_FIELDS = [
	"name",
	"member",
	"member_name",
	"department",
	"period_from",
	"period_to",
	"status",
	"overall_rating",
	"on_time_percent",
	"tasks_completed",
	"tasks_assigned",
	"member_acknowledged",
	"reviewer",
	"modified",
]


@frappe.whitelist()
def list_performance_reviews(department=None, mine=0):
	user = frappe.session.user
	if cint(mine):
		filters = {"member": user, "docstatus": 1}
	else:
		depts = manageable_departments()
		if department:
			check_manage(department)
			depts = [department]
		if not depts:
			return []
		filters = {"department": ["in", depts], "docstatus": ["<", 2]}
	return frappe.get_all(
		"TM Performance Review", filters=filters, fields=REVIEW_LIST_FIELDS, order_by="period_to desc, modified desc"
	)


@frappe.whitelist()
def get_criteria():
	return frappe.get_all(
		"TM Review Criterion", filters={"is_active": 1}, fields=["name", "description"], order_by="creation asc"
	)


@frappe.whitelist()
def preview_member_stats(member, department, period_from, period_to):
	check_manage(department)
	return get_member_stats(member, department, period_from, period_to)


@frappe.whitelist()
def get_performance_review(name):
	doc = frappe.get_doc("TM Performance Review", name)
	doc.check_permission("read")
	data = doc.as_dict()
	data.reviewer_name = frappe.utils.get_fullname(doc.reviewer) if doc.reviewer else None
	manager = can_manage(doc.department)
	data.perms = {
		"can_edit": manager and doc.docstatus == 0,
		"can_submit": manager and doc.docstatus == 0,
		"can_cancel": manager and doc.docstatus == 1 and not doc.member_acknowledged,
		"can_acknowledge": doc.member == frappe.session.user and doc.docstatus == 1 and not doc.member_acknowledged,
	}
	data.tasks = frappe.get_all(
		"TM Task",
		filters={
			"assigned_to": doc.member,
			"department": doc.department,
			"status": ["!=", "Cancelled"],
			"due_date": ["between", [doc.period_from, doc.period_to]],
		},
		fields=["name", "title", "status", "due_date", "completed_on", "review_rating"],
		order_by="due_date asc",
		limit_page_length=200,
	)
	return data


@frappe.whitelist()
def save_performance_review(data):
	if isinstance(data, str):
		data = json.loads(data)
	data = frappe._dict(data)
	check_manage(data.department)
	if data.member not in assignable_users(data.department):
		frappe.throw(_("{0} is not a member of {1}").format(data.member, data.department))

	if data.get("name"):
		doc = frappe.get_doc("TM Performance Review", data.name)
		if doc.docstatus != 0:
			frappe.throw(_("A submitted review cannot be edited"))
		check_manage(doc.department)
	else:
		doc = frappe.new_doc("TM Performance Review")

	for field in ("member", "department", "period_from", "period_to", "strengths", "improvements", "head_remarks"):
		if field in data:
			doc.set(field, data.get(field))
	doc.set("scores", [])
	for row in data.get("scores") or []:
		row = frappe._dict(row)
		if cint(row.score):
			doc.append("scores", {"criterion": row.criterion, "score": cint(row.score), "comment": row.comment})
	doc.save()
	if cint(data.get("submit")):
		doc.submit()
	return get_performance_review(doc.name)


@frappe.whitelist()
def cancel_performance_review(name):
	doc = frappe.get_doc("TM Performance Review", name)
	check_manage(doc.department)
	if doc.docstatus == 1:
		doc.cancel()
	elif doc.docstatus == 0:
		frappe.delete_doc("TM Performance Review", name)
		return None
	return get_performance_review(name)


@frappe.whitelist()
def acknowledge_review(name, comment=None):
	doc = frappe.get_doc("TM Performance Review", name)
	if doc.member != frappe.session.user:
		frappe.throw(_("Only the reviewed member can acknowledge this review"), frappe.PermissionError)
	if doc.docstatus != 1 or doc.member_acknowledged:
		frappe.throw(_("This review cannot be acknowledged"))
	doc.db_set(
		{
			"member_acknowledged": 1,
			"acknowledged_on": now_datetime(),
			"member_comment": (comment or "").strip() or None,
			"status": "Acknowledged",
		}
	)
	from sibbc_tasks import notifications

	notifications.performance_review_acknowledged(doc)
	return get_performance_review(name)
