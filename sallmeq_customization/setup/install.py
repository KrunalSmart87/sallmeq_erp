from __future__ import annotations

from importlib import import_module
from pkgutil import iter_modules

from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

import sallmeq_customization.customizations as customizations_pkg


def after_migrate():
	create_custom_fields(_collect_custom_fields(), update=True)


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
