from __future__ import annotations

from importlib import import_module
from pkgutil import iter_modules

from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

import sallmeq_customization.customizations as customizations_pkg


def after_migrate():
	create_custom_fields(_collect_custom_fields(), update=True)
	from sallmeq_customization.customizations.quotation.quote_builder import sync_quote_builder_print_format

	sync_quote_builder_print_format()
	_set_sales_order_chrome_pdf_generator()


def _collect_custom_fields():
	custom_fields = {}
	for module in iter_modules(customizations_pkg.__path__):
		module_name = f"{customizations_pkg.__name__}.{module.name}.custom_fields"
		try:
			custom_field_module = import_module(module_name)
		except ModuleNotFoundError:
			continue

		for doctype, fields in getattr(custom_field_module, "CUSTOM_FIELDS", {}).items():
			custom_fields.setdefault(doctype, []).extend(fields)

	return custom_fields


def _set_sales_order_chrome_pdf_generator():
	import frappe

	format_names = (
		"Sales Order Standard",
		"Sales Order with Item Image",
	)
	for format_name in format_names:
		if not frappe.db.exists("Print Format", {"name": format_name, "doc_type": "Sales Order"}):
			continue
		frappe.db.set_value(
			"Print Format",
			format_name,
			"pdf_generator",
			"chrome",
			update_modified=False,
		)
	frappe.clear_cache(doctype="Sales Order")
