# Copyright (c) 2026, SIBBC and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt, getdate

from sibbc_tasks import notifications
from sibbc_tasks.utils import assignable_users, check_manage, get_member_stats


class TMPerformanceReview(Document):
	def validate(self):
		if not self.flags.ignore_permissions:
			check_manage(self.department)
		if getdate(self.period_to) < getdate(self.period_from):
			frappe.throw(_("Period To cannot be before Period From"))
		if self.member not in assignable_users(self.department):
			frappe.throw(_("{0} is not a member of {1}").format(self.member, self.department))
		if self.member == frappe.session.user and not self.flags.ignore_permissions:
			frappe.throw(_("You cannot review yourself"))
		self.reviewer = self.reviewer or frappe.session.user
		if self.docstatus == 0:
			self.status = "Draft"
			self.update_stats()
		self.validate_scores()

	def update_stats(self):
		self.update(get_member_stats(self.member, self.department, self.period_from, self.period_to))

	def validate_scores(self):
		seen = set()
		for row in self.scores:
			if not 1 <= cint(row.score) <= 5:
				frappe.throw(_("Row {0}: score must be between 1 and 5").format(row.idx))
			if row.criterion in seen:
				frappe.throw(_("Row {0}: {1} is listed twice").format(row.idx, row.criterion))
			seen.add(row.criterion)
		self.overall_rating = (
			flt(sum(cint(r.score) for r in self.scores) / len(self.scores), 2) if self.scores else 0
		)

	def before_submit(self):
		if not self.scores:
			frappe.throw(_("Please score at least one criterion before submitting"))
		self.status = "Submitted"

	def on_submit(self):
		notifications.performance_review_submitted(self)

	def on_cancel(self):
		self.db_set("status", "Cancelled")
