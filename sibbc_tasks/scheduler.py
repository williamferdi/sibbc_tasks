"""Daily / weekly background jobs."""

import frappe
from frappe.utils import add_days, cint, date_diff, escape_html, formatdate, getdate, nowdate

from sibbc_tasks import notifications
from sibbc_tasks.utils import CLOSED_STATUSES, department_heads, get_settings, portal_url


def update_overdue_flags():
	today = nowdate()
	frappe.db.sql(
		"""update `tabTM Task` set is_overdue = 1
		where is_overdue = 0 and due_date < %s and status not in %s""",
		(today, CLOSED_STATUSES),
	)
	frappe.db.sql(
		"""update `tabTM Task` set is_overdue = 0
		where is_overdue = 1 and (due_date >= %s or status in %s)""",
		(today, CLOSED_STATUSES),
	)
	frappe.db.commit()


def create_recurring_tasks():
	"""Each recurring task hands its schedule over to the copy it creates."""
	today = getdate(nowdate())
	due = frappe.get_all(
		"TM Task",
		filters={
			"recurrence": ["!=", "None"],
			"next_recurrence_date": ["<=", today],
			"status": ["!=", "Cancelled"],
		},
		pluck="name",
	)
	for name in due:
		try:
			_spawn_next(name)
			frappe.db.commit()
		except Exception:
			frappe.db.rollback()
			frappe.log_error(title=f"SIBBC Tasks: recurring task {name} failed")


def _spawn_next(name):
	task = frappe.get_doc("TM Task", name)
	start = getdate(task.next_recurrence_date)
	span = date_diff(task.due_date, task.start_date) if task.due_date and task.start_date else 0
	new = frappe.copy_doc(task)
	new.update(
		{
			"status": "Open",
			"start_date": start,
			"due_date": add_days(start, max(span, 0)),
			"next_recurrence_date": None,
			"completed_on": None,
			"review_rating": 0,
			"review_remarks": None,
			"reviewed_by": None,
			"reviewed_on": None,
			"review_rounds": 0,
			"assigned_by": task.assigned_by,
		}
	)
	for row in new.checklist:
		row.is_done = 0
		row.done_by = None
		row.done_on = None
	new.flags.ignore_permissions = True
	new.insert()
	# the old task no longer repeats; the new one carries the schedule forward
	task.db_set({"recurrence": "None", "next_recurrence_date": None}, update_modified=False)


def _open_tasks(filters):
	return frappe.get_all(
		"TM Task",
		filters={"status": ["not in", CLOSED_STATUSES], **filters},
		fields=["name", "title", "department", "due_date", "assigned_to", "priority"],
		order_by="due_date asc",
	)


def _task_list_html(tasks):
	items = "".join(
		f'<li><a href="{portal_url("task/" + t.name)}">{escape_html(t.title)}</a> '
		f"— {escape_html(t.department)}, due {formatdate(t.due_date)}</li>"
		for t in tasks
	)
	return f"<ul>{items}</ul>"


def send_due_reminders():
	settings = get_settings()
	if not cint(settings.send_email_notifications):
		return
	today = getdate(nowdate())
	horizon = add_days(today, max(cint(settings.reminder_days_before_due), 0))
	upcoming = _open_tasks({"due_date": ["between", [today, horizon]]})
	overdue = _open_tasks({"due_date": ["<", today]})

	by_user = {}
	for t in upcoming:
		by_user.setdefault(t.assigned_to, {"upcoming": [], "overdue": []})["upcoming"].append(t)
	for t in overdue:
		by_user.setdefault(t.assigned_to, {"upcoming": [], "overdue": []})["overdue"].append(t)

	for user, groups in by_user.items():
		body = ""
		if groups["overdue"]:
			body += f"<p><b style='color:#dc2626'>Overdue ({len(groups['overdue'])})</b></p>"
			body += _task_list_html(groups["overdue"])
		if groups["upcoming"]:
			body += f"<p><b>Due soon ({len(groups['upcoming'])})</b></p>"
			body += _task_list_html(groups["upcoming"])
		notifications.send(
			[user], "Your task reminders", body, link=portal_url("my"), skip_self=False
		)


def send_weekly_digest():
	settings = get_settings()
	if not cint(settings.send_weekly_digest) or not cint(settings.send_email_notifications):
		return
	today = getdate(nowdate())
	week_ago = add_days(today, -7)
	for dept in frappe.get_all("TM Department", filters={"is_active": 1}, pluck="name"):
		base = {"department": dept}
		open_count = frappe.db.count("TM Task", {**base, "status": ["not in", CLOSED_STATUSES]})
		completed = frappe.db.count(
			"TM Task", {**base, "status": "Completed", "completed_on": [">=", week_ago]}
		)
		waiting = frappe.db.count("TM Task", {**base, "status": "Submitted for Review"})
		overdue = _open_tasks({**base, "due_date": ["<", today]})
		if not (open_count or completed):
			continue
		body = (
			f"<p>Weekly summary for <b>{escape_html(dept)}</b></p>"
			f"<ul><li>Completed in the last 7 days: <b>{completed}</b></li>"
			f"<li>Open tasks: <b>{open_count}</b></li>"
			f"<li>Waiting for your review: <b>{waiting}</b></li>"
			f"<li>Overdue: <b>{len(overdue)}</b></li></ul>"
		)
		if overdue:
			body += "<p><b>Overdue tasks</b></p>" + _task_list_html(overdue[:20])
		notifications.send(
			department_heads(dept),
			f"Weekly task summary — {dept}",
			body,
			link=portal_url(f"dashboard/{dept}"),
			skip_self=False,
		)
