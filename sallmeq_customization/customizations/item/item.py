from __future__ import annotations

import frappe
from frappe.utils import cint

from sallmeq_customization.customizations.item.specifications_sync import (
	_build_editable_map,
	enqueue_or_sync_template_variants,
	has_template_sync_source_changes,
	sync_item_specifications,
)


def validate(doc, _event=None):
	sync_item_specifications(doc)


def on_update(doc, _event=None):
	if _is_system_update(doc):
		return

	if not cint(doc.get("has_variants")) or doc.get("variant_of"):
		return

	previous = doc.get_doc_before_save()
	if previous and not has_template_sync_source_changes(doc, previous):
		return

	previous_parameters = set(
		_build_editable_map(previous.get("specifications") or []).keys() if previous else []
	)
	current_parameters = set(_build_editable_map(doc.get("specifications") or []).keys())
	removed_parameters = tuple(sorted(previous_parameters - current_parameters))

	enqueue_or_sync_template_variants(doc.name, removed_parameters)


def _is_system_update(doc):
	return bool(
		getattr(doc.flags, "spec_sync_from_template", False)
		or bool(getattr(frappe.flags, "in_specifications_sync", False))
		or bool(getattr(frappe.flags, "in_patch", False))
		or bool(getattr(frappe.flags, "in_migrate", False))
		or bool(getattr(frappe.flags, "in_install", False))
	)
