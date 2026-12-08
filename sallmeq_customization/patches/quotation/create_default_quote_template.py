from __future__ import annotations

import frappe


def execute() -> None:
	"""Create the default Quote Template once, if no template exists."""
	if frappe.db.exists("Quote Template", {"is_default": 1}) or frappe.db.exists("DocType", "Quote Template") is None:
		return
	if frappe.db.exists("Quote Template"):
		return

	frappe.get_doc(
		{
			"doctype": "Quote Template",
			"template_name": "Default Quote Template",
			"is_default": 1,
			"intro": "Dear {{ doc.customer_name }},",
			"terms": "Thank you for your business.",
			"show_specifications": 1,
			"show_item_images": 0,
		}
	).insert(ignore_permissions=True)
