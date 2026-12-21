import frappe


def execute():
	"""Turn on 'Allow Members to Delete Tasks They Created' for sites installed before the setting existed."""
	frappe.reload_doc("sibbc_tasks", "doctype", "tm_settings")
	if frappe.db.get_single_value("TM Settings", "allow_member_task_deletion") is None or not frappe.db.exists(
		"Singles", {"doctype": "TM Settings", "field": "allow_member_task_deletion"}
	):
		frappe.db.set_single_value("TM Settings", "allow_member_task_deletion", 1)
