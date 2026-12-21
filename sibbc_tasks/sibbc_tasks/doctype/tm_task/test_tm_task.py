# Copyright (c) 2026, SIBBC and contributors
# Run with: bench --site <test-site> run-tests --app sibbc_tasks

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from sibbc_tasks.api import review as review_api
from sibbc_tasks.api import tasks as task_api
from sibbc_tasks.install import create_roles
from sibbc_tasks.utils import get_member_stats

HEAD_A = "tm_head_a@example.com"
HEAD_B = "tm_head_b@example.com"
MEMBER_A = "tm_member_a@example.com"
MEMBER_B = "tm_member_b@example.com"
DEPT_A = "_TM Test Dept A"
DEPT_B = "_TM Test Dept B"


def as_user(user):
	frappe.set_user(user)
	if hasattr(frappe.local, "request_cache"):
		frappe.local.request_cache.clear()


def make_user(email):
	if not frappe.db.exists("User", email):
		frappe.get_doc(
			{"doctype": "User", "email": email, "first_name": email.split("@")[0], "user_type": "Website User", "send_welcome_email": 0}
		).insert(ignore_permissions=True)


class TestTMTask(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		as_user("Administrator")
		create_roles()
		for u in (HEAD_A, HEAD_B, MEMBER_A, MEMBER_B):
			make_user(u)
		for dept, head in ((DEPT_A, HEAD_A), (DEPT_B, HEAD_B)):
			if not frappe.db.exists("TM Department", dept):
				frappe.get_doc({"doctype": "TM Department", "department_name": dept, "head": head}).insert()
		for user, dept in ((MEMBER_A, DEPT_A), (MEMBER_B, DEPT_B)):
			if not frappe.db.exists("TM Department Member", {"user": user, "department": dept}):
				frappe.get_doc({"doctype": "TM Department Member", "user": user, "department": dept}).insert()
		frappe.db.commit()

	def tearDown(self):
		as_user("Administrator")

	def new_task(self, dept=DEPT_A, assignee=MEMBER_A, user=HEAD_A, **kw):
		as_user(user)
		name = task_api.create_task(
			{"title": kw.pop("title", "Test task"), "department": dept, "assigned_to": assignee, "due_date": add_days(nowdate(), 3), **kw}
		)
		return name

	def test_roles_assigned(self):
		self.assertIn("TM Department Head", frappe.get_roles(HEAD_A))
		self.assertIn("TM Member", frappe.get_roles(MEMBER_A))

	def test_department_isolation(self):
		a = self.new_task()
		b = self.new_task(dept=DEPT_B, assignee=MEMBER_B, user=HEAD_B)

		as_user(HEAD_A)
		visible = frappe.get_list("TM Task", pluck="name")
		self.assertIn(a, visible)
		self.assertNotIn(b, visible)
		self.assertRaises(frappe.PermissionError, task_api.get_task, b)

		as_user(MEMBER_B)
		visible = frappe.get_list("TM Task", pluck="name")
		self.assertIn(b, visible)
		self.assertNotIn(a, visible)

	def test_head_cannot_assign_outside_department(self):
		self.assertRaises(frappe.ValidationError, self.new_task, assignee=MEMBER_B)

	def test_member_review_flow(self):
		name = self.new_task(requires_review=1)

		as_user(MEMBER_A)
		task_api.set_status(name, "In Progress")
		self.assertRaises(frappe.ValidationError, task_api.set_status, name, "Completed")
		task_api.set_status(name, "Submitted for Review")

		# member cannot review own task
		self.assertRaises(frappe.PermissionError, review_api.review_task, name, "approve", 5)

		as_user(HEAD_A)
		review_api.review_task(name, "changes", remarks="Please add totals")
		self.assertEqual(frappe.db.get_value("TM Task", name, "status"), "Changes Requested")

		as_user(MEMBER_A)
		task_api.set_status(name, "Submitted for Review")

		as_user(HEAD_A)
		review_api.review_task(name, "approve", rating=4)
		task = frappe.get_doc("TM Task", name)
		self.assertEqual(task.status, "Completed")
		self.assertEqual(task.review_rating, 4)
		self.assertTrue(task.completed_on)
		self.assertEqual(frappe.db.count("TM Task Review Log", {"task": name}), 2)

	def test_member_cannot_change_protected_fields(self):
		name = self.new_task()
		as_user(MEMBER_A)
		self.assertRaises(
			frappe.PermissionError, task_api.update_task, name, {"due_date": add_days(nowdate(), 30)}
		)

	def test_member_creates_own_task(self):
		as_user(MEMBER_A)
		name = task_api.create_task({"title": "My own", "department": DEPT_A, "assigned_to": HEAD_A})
		# assignee is forced to the member themselves
		self.assertEqual(frappe.db.get_value("TM Task", name, "assigned_to"), MEMBER_A)
		self.assertRaises(
			frappe.PermissionError, task_api.create_task, {"title": "x", "department": DEPT_B}
		)

	def test_member_deletes_own_task(self):
		as_user(MEMBER_A)
		name = task_api.create_task({"title": "Delete me", "department": DEPT_A, "requires_review": 1})
		task_api.set_status(name, "In Progress")
		self.assertTrue(task_api.get_task(name)["perms"]["can_delete"])
		task_api.delete_task(name)
		self.assertFalse(frappe.db.exists("TM Task", name))

	def test_member_cannot_delete_reviewed_or_assigned_task(self):
		# own task already submitted for review
		as_user(MEMBER_A)
		own = task_api.create_task({"title": "Under review", "department": DEPT_A, "requires_review": 1})
		task_api.set_status(own, "Submitted for Review")
		self.assertFalse(task_api.get_task(own)["perms"]["can_delete"])
		self.assertRaises(frappe.PermissionError, task_api.delete_task, own)

		# task the head assigned
		assigned = self.new_task()
		as_user(MEMBER_A)
		self.assertFalse(task_api.get_task(assigned)["perms"]["can_delete"])
		self.assertRaises(frappe.PermissionError, task_api.delete_task, assigned)
		self.assertRaises(frappe.PermissionError, frappe.delete_doc, "TM Task", assigned)

		# member of another department can't see it at all
		as_user(MEMBER_B)
		self.assertRaises(frappe.PermissionError, task_api.delete_task, own)

	def test_member_delete_can_be_switched_off(self):
		frappe.db.set_single_value("TM Settings", "allow_member_task_deletion", 0)
		frappe.clear_document_cache("TM Settings", "TM Settings")
		try:
			as_user(MEMBER_A)
			name = task_api.create_task({"title": "Keep me", "department": DEPT_A})
			self.assertRaises(frappe.PermissionError, task_api.delete_task, name)
		finally:
			as_user("Administrator")
			frappe.db.set_single_value("TM Settings", "allow_member_task_deletion", 1)
			frappe.clear_document_cache("TM Settings", "TM Settings")

	def test_head_delete_removes_review_history(self):
		name = self.new_task(requires_review=1)
		as_user(MEMBER_A)
		task_api.set_status(name, "Submitted for Review")
		as_user(HEAD_A)
		review_api.review_task(name, "changes", remarks="Redo")
		task_api.set_status(name, "Cancelled")
		task_api.delete_task(name)
		self.assertFalse(frappe.db.exists("TM Task", name))
		self.assertEqual(frappe.db.count("TM Task Review Log", {"task": name}), 0)

	def test_member_stats(self):
		name = self.new_task(requires_review=0, due_date=nowdate())
		as_user(MEMBER_A)
		task_api.set_status(name, "Completed")
		as_user("Administrator")
		stats = get_member_stats(MEMBER_A, DEPT_A, add_days(nowdate(), -1), add_days(nowdate(), 1))
		self.assertGreaterEqual(stats["tasks_completed"], 1)
		self.assertGreaterEqual(stats["completed_on_time"], 1)
