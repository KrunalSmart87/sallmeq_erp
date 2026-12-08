from __future__ import annotations

import frappe
from frappe.model.document import Document


class QuoteTemplate(Document):
	def validate(self):
		if self.is_default:
			frappe.db.sql(
				"""
				update `tabQuote Template` set is_default=0 where name != %s
				""",
				(self.name,),
			)
