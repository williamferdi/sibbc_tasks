import frappe
from frappe.utils import cint

from sibbc_tasks.utils import (
	get_settings,
	headed_departments,
	is_tm_admin,
	manageable_departments,
	member_departments,
)


@frappe.whitelist()
def get_boot():
	"""Everything the portal needs on first load."""
	user = frappe.session.user
	if user == "Guest":
		frappe.throw("Please log in", frappe.AuthenticationError)

	manageable = manageable_departments(user)
	visible = sorted(set(manageable) | set(member_departments(user)))
	departments = frappe.get_all(
		"TM Department",
		filters={"name": ["in", visible or [""]]},
		fields=["name", "code", "color", "head", "head_name"],
		order_by="name asc",
	)
	for d in departments:
		d.can_manage = d.name in manageable
		d.is_member = d.name in member_departments(user)

	settings = get_settings()
	user_doc = frappe.db.get_value("User", user, ["full_name", "user_image", "user_type"], as_dict=True)
	return {
		"user": user,
		"full_name": user_doc.full_name or user,
		"user_image": user_doc.user_image,
		"is_system_user": user_doc.user_type == "System User",
		"is_admin": is_tm_admin(user),
		"is_head": bool(headed_departments(user)),
		"departments": departments,
		"settings": {
			"portal_title": settings.portal_title or "SIBBC Tasks",
			"allow_member_task_creation": cint(settings.allow_member_task_creation),
			"require_review_by_default": cint(settings.require_review_by_default),
		},
	}
