from __future__ import annotations

from contextlib import contextmanager

import frappe


def execute():
	with _patch_context():
		frappe.delete_doc_if_exists("Custom Field", "Item-sheet_moc", force=True)

		if frappe.db.has_column("Item", "sheet_moc"):
			frappe.db.sql_ddl("ALTER TABLE `tabItem` DROP COLUMN `sheet_moc`")

		frappe.clear_cache(doctype="Item")


@contextmanager
def _patch_context():
	previous = bool(getattr(frappe.flags, "in_patch", False))
	frappe.flags.in_patch = True
	try:
		yield
	finally:
		frappe.flags.in_patch = previous
