from __future__ import annotations

from contextlib import contextmanager

import frappe
from frappe import _

CHILD_DOCTYPE = "Item Specification Row"


def execute():
	with _patch_context():
		if not frappe.db.exists("DocType", CHILD_DOCTYPE):
			return

		doc = frappe.get_doc("DocType", CHILD_DOCTYPE)
		if not doc.custom:
			frappe.throw(
				_("Item Specification Row must remain a custom DocType before applying Sallmeq patches.")
			)

		doc.module = "Sallmeq ERP"
		doc.istable = 1
		doc.editable_grid = 1

		fields = []
		existing_by_fieldname = {}
		for field in doc.fields:
			if field.fieldname in {"type", "values", "source_attribute"}:
				continue
			existing_by_fieldname[field.fieldname] = field
			fields.append(field)

		_ensure_field(fields, existing_by_fieldname, "parameter", "Parameter", "Data", reqd=1)
		_ensure_field(fields, existing_by_fieldname, "value", "Value", "Data")
		_ensure_field(
			fields,
			existing_by_fieldname,
			"is_default",
			"Is Default",
			"Check",
			hidden=1,
			read_only=1,
		)
		_ensure_field(
			fields,
			existing_by_fieldname,
			"attribute",
			"Attribute",
			"Link",
			options="Item Attribute",
			hidden=1,
			read_only=1,
		)

		for field in fields:
			if field.fieldname == "parameter":
				field.reqd = 1
				field.fieldtype = "Data"
				field.in_list_view = 1
			if field.fieldname == "value":
				field.fieldtype = "Data"
				field.in_list_view = 1
			if field.fieldname in {"is_default", "attribute"}:
				field.hidden = 1
				field.read_only = 1

		doc.set("fields", fields)
		doc.save(ignore_permissions=True)

		for fieldname in ("type", "values", "source_attribute"):
			custom_field_names = frappe.get_all(
				"Custom Field",
				filters={"dt": CHILD_DOCTYPE, "fieldname": fieldname},
				pluck="name",
			)
			for custom_field_name in custom_field_names:
				frappe.delete_doc("Custom Field", custom_field_name, force=1)

		if frappe.db.has_column(CHILD_DOCTYPE, "value") and frappe.db.has_column(CHILD_DOCTYPE, "values"):
			frappe.db.sql(
				"""
				UPDATE `tabItem Specification Row`
				SET `value` = IFNULL(NULLIF(`value`, ''), IFNULL(`values`, ''))
				WHERE IFNULL(`value`, '') = '' OR IFNULL(`values`, '') != ''
				"""
			)

		if frappe.db.has_column(CHILD_DOCTYPE, "attribute") and frappe.db.has_column(
			CHILD_DOCTYPE, "source_attribute"
		):
			frappe.db.sql(
				"""
				UPDATE `tabItem Specification Row`
				SET `attribute` = IFNULL(NULLIF(`attribute`, ''), IFNULL(`source_attribute`, ''))
				WHERE IFNULL(`attribute`, '') = '' OR IFNULL(`source_attribute`, '') != ''
				"""
			)

		for legacy_column in ("type", "values", "source_attribute"):
			if frappe.db.has_column(CHILD_DOCTYPE, legacy_column):
				frappe.db.sql_ddl(
					f"ALTER TABLE `tab{CHILD_DOCTYPE}` DROP COLUMN `{legacy_column}`"
				)

		frappe.clear_cache(doctype=CHILD_DOCTYPE)
		frappe.clear_cache(doctype="Item")


def _ensure_field(fields, existing_by_fieldname, fieldname, label, fieldtype, **properties):
	if fieldname in existing_by_fieldname:
		return

	fields.append(
		frappe._dict(
			{
				"fieldname": fieldname,
				"label": label,
				"fieldtype": fieldtype,
				**properties,
			}
		)
	)


@contextmanager
def _patch_context():
	previous = bool(getattr(frappe.flags, "in_patch", False))
	frappe.flags.in_patch = True
	try:
		yield
	finally:
		frappe.flags.in_patch = previous
