app_name = "sibbc_tasks"
app_title = "SIBBC Tasks"
app_publisher = "SIBBC"
app_description = "Department-based task management and review system"
app_email = "noreply@sibbc.org"
app_license = "mit"
required_apps = ["frappe"]

# NOTE: This app is intentionally isolated. It only defines hooks for its own
# "TM *" DocTypes and its own /tasks route. It never adds custom fields,
# overrides or doc_events to DocTypes that belong to other apps.

add_to_apps_screen = [
	{
		"name": "sibbc_tasks",
		"logo": "/assets/sibbc_tasks/images/logo.svg",
		"title": "Tasks",
		"route": "/tasks",
		"has_permission": "sibbc_tasks.permissions.has_app_permission",
	}
]

# Install / migrate
before_install = "sibbc_tasks.install.before_install"
after_install = "sibbc_tasks.install.after_install"
after_migrate = "sibbc_tasks.install.after_migrate"
after_uninstall = "sibbc_tasks.install.after_uninstall"

# Portal (Vue single page app served at /tasks)
website_route_rules = [
	{"from_route": "/tasks/<path:app_path>", "to_route": "tasks"},
]

# Website users holding only our roles land on the task portal after login
role_home_page = {
	"TM Member": "tasks",
	"TM Department Head": "tasks",
}

# Department scoped permissions (own DocTypes only)
permission_query_conditions = {
	"TM Task": "sibbc_tasks.permissions.task_query",
	"TM Department": "sibbc_tasks.permissions.department_query",
	"TM Department Member": "sibbc_tasks.permissions.department_member_query",
	"TM Task Review Log": "sibbc_tasks.permissions.review_log_query",
	"TM Performance Review": "sibbc_tasks.permissions.performance_review_query",
}

has_permission = {
	"TM Task": "sibbc_tasks.permissions.task_has_permission",
	"TM Department": "sibbc_tasks.permissions.department_has_permission",
	"TM Department Member": "sibbc_tasks.permissions.department_member_has_permission",
	"TM Task Review Log": "sibbc_tasks.permissions.review_log_has_permission",
	"TM Performance Review": "sibbc_tasks.permissions.performance_review_has_permission",
}

# Scheduled jobs
scheduler_events = {
	"daily": [
		"sibbc_tasks.scheduler.update_overdue_flags",
		"sibbc_tasks.scheduler.create_recurring_tasks",
		"sibbc_tasks.scheduler.send_due_reminders",
	],
	"weekly": [
		"sibbc_tasks.scheduler.send_weekly_digest",
	],
}
