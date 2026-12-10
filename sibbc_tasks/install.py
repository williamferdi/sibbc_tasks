import frappe

# role name -> desk access
ROLES = {
	"TM Admin": 1,
	"TM Department Head": 0,
	"TM Member": 0,
}

DEFAULT_CRITERIA = [
	("Quality of Work", "Accuracy, thoroughness and standard of completed tasks"),
	("Timeliness", "Meets due dates and deadlines"),
	("Teamwork", "Cooperation and communication with colleagues"),
	("Initiative", "Takes ownership and proposes improvements"),
	("Reliability", "Can be depended on to follow through"),
]


def before_install():
	create_roles()


def after_install():
	create_roles()
	create_default_criteria()
	setup_settings()


def after_migrate():
	create_roles()


def after_uninstall():
	for role in ROLES:
		if frappe.db.exists("Role", role):
			try:
				frappe.delete_doc("Role", role, ignore_permissions=True, force=True)
			except Exception:
				frappe.log_error(title=f"SIBBC Tasks: could not delete role {role}")


def create_roles():
	for role, desk_access in ROLES.items():
		if not frappe.db.exists("Role", role):
			frappe.get_doc(
				{"doctype": "Role", "role_name": role, "desk_access": desk_access}
			).insert(ignore_permissions=True)


def create_default_criteria():
	for name, description in DEFAULT_CRITERIA:
		if not frappe.db.exists("TM Review Criterion", name):
			frappe.get_doc(
				{
					"doctype": "TM Review Criterion",
					"criterion_name": name,
					"description": description,
					"is_active": 1,
				}
			).insert(ignore_permissions=True)


def setup_settings():
	settings = frappe.get_single("TM Settings")
	settings.reminder_days_before_due = settings.reminder_days_before_due or 1
	settings.portal_title = settings.portal_title or "SIBBC Tasks"
	settings.flags.ignore_permissions = True
	settings.save()
