import json

import frappe
from frappe import _
from frappe.utils import cint

from sibbc_tasks.utils import is_tm_admin


def _check_admin():
	if not is_tm_admin():
		frappe.throw(_("Only Task Admins can manage departments"), frappe.PermissionError)


@frappe.whitelist()
def list_departments():
	_check_admin()
	depts = frappe.get_all(
		"TM Department",
		fields=["name", "department_name", "code", "color", "head", "head_name", "is_active", "description"],
		order_by="is_active desc, name asc",
	)
	for d in depts:
		d.deputies = frappe.get_all(
			"TM Department Deputy",
			filters={"parent": d.name, "parenttype": "TM Department"},
			fields=["user", "full_name"],
			order_by="idx",
		)
		d.members = frappe.db.count("TM Department Member", {"department": d.name, "is_active": 1})
	return depts


@frappe.whitelist()
def save_department(data):
	_check_admin()
	if isinstance(data, str):
		data = json.loads(data)
	data = frappe._dict(data)
	if data.get("name") and frappe.db.exists("TM Department", data.name):
		doc = frappe.get_doc("TM Department", data.name)
	else:
		doc = frappe.new_doc("TM Department")
		doc.department_name = (data.department_name or "").strip()
	for field in ("code", "color", "head", "description"):
		if field in data:
			doc.set(field, data.get(field))
	if "is_active" in data:
		doc.is_active = cint(data.is_active)
	if "deputies" in data:
		doc.set("deputies", [])
		for user in data.deputies or []:
			if user:
				doc.append("deputies", {"user": user})
	doc.save()
	return doc.name
