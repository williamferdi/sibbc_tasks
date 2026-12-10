import frappe
from frappe import _
from frappe.utils import cint, getdate, nowdate, validate_email_address

from sibbc_tasks.utils import CLOSED_STATUSES, check_manage, department_heads


@frappe.whitelist()
def list_members(department, include_inactive=0):
	check_manage(department)
	filters = {"department": department}
	if not cint(include_inactive):
		filters["is_active"] = 1
	members = frappe.get_all(
		"TM Department Member",
		filters=filters,
		fields=["name", "user", "full_name", "designation", "role_in_dept", "mobile_no", "is_active", "joined_on"],
		order_by="full_name asc",
	)
	today = getdate(nowdate())
	month_start = today.replace(day=1)
	users = [m.user for m in members]
	stats = {}
	if users:
		for row in frappe.db.sql(
			"""select assigned_to,
				sum(status not in %(closed)s) as open_tasks,
				sum(status not in %(closed)s and due_date < %(today)s) as overdue,
				sum(status = 'Submitted for Review') as in_review,
				sum(status = 'Completed' and completed_on >= %(month_start)s) as done_this_month
			from `tabTM Task`
			where department = %(dept)s and assigned_to in %(users)s
			group by assigned_to""",
			{
				"closed": CLOSED_STATUSES,
				"today": today,
				"month_start": month_start,
				"dept": department,
				"users": users,
			},
			as_dict=True,
		):
			stats[row.assigned_to] = row
	for m in members:
		s = stats.get(m.user) or {}
		m.open_tasks = cint(s.get("open_tasks"))
		m.overdue = cint(s.get("overdue"))
		m.in_review = cint(s.get("in_review"))
		m.done_this_month = cint(s.get("done_this_month"))
		m.user_image = frappe.db.get_value("User", m.user, "user_image")
	heads = department_heads(department)
	return {
		"members": members,
		"heads": [{"user": h, "full_name": frappe.utils.get_fullname(h)} for h in heads],
	}


@frappe.whitelist()
def add_member(department, email, full_name=None, designation=None, role_in_dept="Member", mobile_no=None, send_welcome=1):
	"""Add a person to a department. Creates a portal (Website) user if they don't have an account yet.
	Existing accounts are only linked; their user type and other roles are left untouched."""
	check_manage(department)
	email = (email or "").strip().lower()
	if not validate_email_address(email):
		frappe.throw(_("Please enter a valid email address"))

	created = False
	if frappe.db.exists("User", email):
		if not frappe.db.get_value("User", email, "enabled"):
			frappe.throw(_("The account {0} is disabled. Please ask the system administrator.").format(email))
	else:
		full_name = (full_name or "").strip()
		if not full_name:
			frappe.throw(_("Full name is required for a new user"))
		first, _sep, last = full_name.partition(" ")
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": first,
				"last_name": last or None,
				"user_type": "Website User",
				"enabled": 1,
				"mobile_no": mobile_no or None,
				"send_welcome_email": cint(send_welcome),
			}
		)
		user.flags.ignore_permissions = True
		user.insert()
		created = True

	existing = frappe.db.get_value(
		"TM Department Member", {"user": email, "department": department}, ["name", "is_active"], as_dict=True
	)
	if existing:
		if existing.is_active:
			frappe.throw(_("{0} is already in this department").format(email))
		member = frappe.get_doc("TM Department Member", existing.name)
		member.is_active = 1
	else:
		member = frappe.new_doc("TM Department Member")
		member.user = email
		member.department = department
		member.joined_on = nowdate()
	member.designation = designation or member.designation
	member.role_in_dept = role_in_dept or "Member"
	member.mobile_no = mobile_no or member.mobile_no
	member.flags.ignore_permissions = True
	member.save()
	return {"name": member.name, "user_created": created}


@frappe.whitelist()
def update_member(name, designation=None, role_in_dept=None, mobile_no=None, is_active=None):
	member = frappe.get_doc("TM Department Member", name)
	check_manage(member.department)
	if designation is not None:
		member.designation = designation
	if role_in_dept:
		member.role_in_dept = role_in_dept
	if mobile_no is not None:
		member.mobile_no = mobile_no
	if is_active is not None:
		member.is_active = cint(is_active)
		if not member.is_active:
			open_tasks = frappe.db.count(
				"TM Task",
				{"assigned_to": member.user, "department": member.department, "status": ["not in", CLOSED_STATUSES]},
			)
			if open_tasks:
				frappe.throw(
					_("{0} still has {1} open task(s) in this department. Reassign them first.").format(
						member.full_name or member.user, open_tasks
					)
				)
	member.flags.ignore_permissions = True
	member.save()
	return "ok"


@frappe.whitelist()
def reassign_open_tasks(department, from_user, to_user):
	check_manage(department)
	names = frappe.get_all(
		"TM Task",
		filters={"department": department, "assigned_to": from_user, "status": ["not in", CLOSED_STATUSES]},
		pluck="name",
	)
	for name in names:
		doc = frappe.get_doc("TM Task", name)
		doc.assigned_to = to_user
		doc.save()
	return len(names)


@frappe.whitelist()
def search_users(txt):
	"""Lets a head find an existing account by name/email before creating a new one."""
	from sibbc_tasks.utils import is_tm_admin, manageable_departments

	if not (is_tm_admin() or manageable_departments()):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	txt = (txt or "").strip()
	if len(txt) < 3:
		return []
	return frappe.get_all(
		"User",
		filters=[["enabled", "=", 1], ["name", "not in", ["Administrator", "Guest"]]],
		or_filters=[["name", "like", f"%{txt}%"], ["full_name", "like", f"%{txt}%"]],
		fields=["name as value", "full_name as label"],
		limit_page_length=10,
	)

