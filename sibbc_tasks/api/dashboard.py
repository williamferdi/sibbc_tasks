import frappe
from frappe import _
from frappe.utils import add_days, cint, flt, getdate, nowdate

from sibbc_tasks.api.tasks import TASK_FIELDS, _decorate
from sibbc_tasks.utils import CLOSED_STATUSES, check_manage, is_tm_admin, sql_in


def _counts(where, params):
	today = getdate(nowdate())
	params = {**params, "closed": CLOSED_STATUSES, "today": today, "week": add_days(today, 7),
		"month_start": today.replace(day=1)}
	return frappe.db.sql(
		f"""select
			sum(status not in %(closed)s) as open,
			sum(status not in %(closed)s and due_date < %(today)s) as overdue,
			sum(status not in %(closed)s and due_date between %(today)s and %(week)s) as due_week,
			sum(status = 'Submitted for Review') as to_review,
			sum(status = 'Completed' and completed_on >= %(month_start)s) as done_month,
			sum(status = 'Completed' and completed_on >= %(month_start)s
				and date(completed_on) <= due_date) as on_time_month
		from `tabTM Task` where {where}""",
		params,
		as_dict=True,
	)[0]


def _cards(row):
	done = cint(row.done_month)
	return {
		"open": cint(row.open),
		"overdue": cint(row.overdue),
		"due_week": cint(row.due_week),
		"to_review": cint(row.to_review),
		"done_month": done,
		"on_time_percent": flt(cint(row.on_time_month) * 100.0 / done, 0) if done else None,
	}


@frappe.whitelist()
def department_summary(department):
	check_manage(department)
	today = getdate(nowdate())
	cards = _cards(_counts("department = %(dept)s", {"dept": department}))

	by_status = frappe.db.sql(
		"""select status, count(*) as count from `tabTM Task`
		where department = %s and status != 'Cancelled' group by status""",
		department,
		as_dict=True,
	)

	workload = frappe.db.sql(
		"""select assigned_to, max(assigned_to_name) as full_name,
			sum(status not in %(closed)s) as open,
			sum(status not in %(closed)s and due_date < %(today)s) as overdue,
			sum(status = 'Completed' and completed_on >= %(since)s) as done_30,
			sum(status = 'Completed' and completed_on >= %(since)s and date(completed_on) <= due_date) as on_time_30,
			avg(case when status = 'Completed' and review_rating > 0 then review_rating end) as avg_rating
		from `tabTM Task`
		where department = %(dept)s
		group by assigned_to
		order by open desc""",
		{"closed": CLOSED_STATUSES, "today": today, "since": add_days(today, -30), "dept": department},
		as_dict=True,
	)
	for w in workload:
		w.open, w.overdue, w.done_30 = cint(w.open), cint(w.overdue), cint(w.done_30)
		w.on_time_percent = flt(cint(w.on_time_30) * 100.0 / w.done_30, 0) if w.done_30 else None
		w.avg_rating = flt(w.avg_rating, 1) if w.avg_rating else None
	workload = [w for w in workload if w.open or w.done_30]

	# completed per week, last 8 weeks
	trend = []
	week_start = add_days(today, -today.weekday())
	for i in range(7, -1, -1):
		start = add_days(week_start, -7 * i)
		end = add_days(start, 7)
		row = frappe.db.sql(
			"""select count(*) as done, sum(date(completed_on) <= due_date) as on_time
			from `tabTM Task` where department = %s and status = 'Completed'
			and completed_on >= %s and completed_on < %s""",
			(department, start, end),
			as_dict=True,
		)[0]
		trend.append({"week": str(start), "done": cint(row.done), "on_time": cint(row.on_time)})

	overdue = frappe.get_all(
		"TM Task",
		filters={"department": department, "status": ["not in", CLOSED_STATUSES], "due_date": ["<", today]},
		fields=TASK_FIELDS,
		order_by="due_date asc",
		limit_page_length=15,
	)
	return {
		"cards": cards,
		"by_status": by_status,
		"workload": workload,
		"trend": trend,
		"overdue": _decorate(overdue),
	}


@frappe.whitelist()
def admin_summary():
	if not is_tm_admin():
		frappe.throw(_("Only Task Admins can see all departments"), frappe.PermissionError)
	rows = []
	for d in frappe.get_all(
		"TM Department", filters={"is_active": 1}, fields=["name", "color", "head_name", "head"], order_by="name"
	):
		cards = _cards(_counts("department = %(dept)s", {"dept": d.name}))
		members = frappe.db.count("TM Department Member", {"department": d.name, "is_active": 1})
		rows.append({**d, **cards, "members": members})
	total = _cards(
		_counts(
			f"department in {sql_in([r['name'] for r in rows])}",
			{},
		)
	)
	return {"departments": rows, "total": total}
