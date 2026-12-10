"""Email + realtime notifications. Uses only frappe.sendmail / publish_realtime,
so nothing is written into other apps' tables."""

import frappe
from frappe.utils import escape_html, formatdate

from sibbc_tasks.utils import department_heads, get_settings, portal_url


def _emails_enabled():
	return bool(get_settings().send_email_notifications)


def _valid_recipients(users, skip_self=True):
	out = []
	for user in dict.fromkeys(filter(None, users)):
		if user in ("Administrator", "Guest"):
			continue
		if skip_self and user == frappe.session.user:
			continue
		if not frappe.db.get_value("User", user, "enabled"):
			continue
		out.append(user)
	return out


def _wrap(body_html, link=None, link_label="Open in Tasks"):
	button = (
		f'<p style="margin-top:20px"><a href="{link}" style="background:#2563eb;color:#fff;'
		f'padding:10px 18px;border-radius:6px;text-decoration:none">{link_label}</a></p>'
		if link
		else ""
	)
	return f'<div style="font-family:Arial,sans-serif;font-size:14px;color:#1f2937">{body_html}{button}</div>'


def send(users, subject, body_html, link=None, doc=None, skip_self=True):
	recipients = _valid_recipients(users, skip_self=skip_self)
	if not recipients:
		return
	for user in recipients:
		frappe.publish_realtime(
			"tm_notification",
			{"subject": subject, "link": link},
			user=user,
			after_commit=True,
		)
	if not _emails_enabled() or not _has_outgoing_account():
		return
	# Email must never block saving a task: log problems instead of raising.
	try:
		frappe.sendmail(
			recipients=recipients,
			subject=subject,
			message=_wrap(body_html, link),
			reference_doctype=doc.doctype if doc else None,
			reference_name=doc.name if doc else None,
			delayed=True,
		)
	except Exception:
		frappe.log_error(title="SIBBC Tasks: could not queue email")


def _has_outgoing_account():
	return bool(
		frappe.db.exists("Email Account", {"default_outgoing": 1, "enable_outgoing": 1})
		or frappe.conf.get("mail_server")
	)


def _task_line(task):
	due = f" — due {formatdate(task.due_date)}" if task.due_date else ""
	return f"<b>{escape_html(task.title)}</b> ({escape_html(task.department)}){due}"


def task_assigned(task):
	send(
		[task.assigned_to],
		f"New task: {task.title}",
		f"<p>{escape_html(frappe.utils.get_fullname(frappe.session.user))} assigned you a task:</p>"
		f"<p>{_task_line(task)}<br>Priority: {escape_html(task.priority)}</p>",
		link=portal_url(f"task/{task.name}"),
		doc=task,
	)


def task_submitted(task):
	send(
		department_heads(task.department),
		f"Review needed: {task.title}",
		f"<p>{escape_html(task.assigned_to_name or task.assigned_to)} submitted a task for your review:</p>"
		f"<p>{_task_line(task)}</p>",
		link=portal_url(f"task/{task.name}"),
		doc=task,
	)


def task_reviewed(task, action, remarks=None):
	verb = "approved" if action == "Approved" else "sent back"
	body = f"<p>Your task was <b>{verb}</b>:</p><p>{_task_line(task)}</p>"
	if remarks:
		body += f"<p><i>{escape_html(remarks)}</i></p>"
	send(
		[task.assigned_to],
		f"Task {verb}: {task.title}",
		body,
		link=portal_url(f"task/{task.name}"),
		doc=task,
	)


def task_status_changed(task, old_status):
	"""Tell the assignee when someone else changes status (e.g. head cancels / reopens)."""
	send(
		[task.assigned_to],
		f"Task {task.status.lower()}: {task.title}",
		f"<p>Status changed from {escape_html(old_status)} to <b>{escape_html(task.status)}</b>:</p>"
		f"<p>{_task_line(task)}</p>",
		link=portal_url(f"task/{task.name}"),
		doc=task,
	)


def performance_review_submitted(review):
	send(
		[review.member],
		"Your performance review is ready",
		f"<p>Your performance review for {formatdate(review.period_from)} – {formatdate(review.period_to)} "
		f"({escape_html(review.department)}) has been shared with you. Please read and acknowledge it.</p>",
		link=portal_url(f"performance/{review.name}"),
		doc=review,
	)


def performance_review_acknowledged(review):
	send(
		[review.reviewer],
		f"Review acknowledged by {review.member_name or review.member}",
		f"<p>{escape_html(review.member_name or review.member)} acknowledged their performance review.</p>"
		+ (f"<p><i>{escape_html(review.member_comment)}</i></p>" if review.member_comment else ""),
		link=portal_url(f"performance/{review.name}"),
		doc=review,
	)
