from urllib.parse import quote

import frappe

no_cache = 1


def get_context(context):
	if frappe.session.user == "Guest":
		frappe.local.flags.redirect_location = "/login?redirect-to=" + quote(frappe.request.path)
		raise frappe.Redirect

	from sibbc_tasks.permissions import has_app_permission

	context.no_access = not has_app_permission()
	context.csrf_token = frappe.sessions.get_csrf_token()
	frappe.db.commit()  # get_csrf_token may write to the session
	context.site_name = frappe.local.site
	context.title = "Tasks"
	return context
