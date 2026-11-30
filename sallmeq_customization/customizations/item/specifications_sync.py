from __future__ import annotations

from contextlib import contextmanager

import frappe
from frappe import _
from frappe.utils import cint, cstr

CHILD_DOCTYPE = "Item Specification Row"
VARIANT_SYNC_THRESHOLD = 25
VARIANT_BATCH_SIZE = 100


def sync_item_specifications(doc, removed_template_parameters=None):
	template = _get_template(doc)
	template_editable_map = (
		_build_editable_map(template.get("specifications") or []) if template else {}
	)

	if template and _should_enforce_immutability_guards(doc):
		_assert_variant_template_rows_immutable(doc, template_editable_map)

	_assert_default_rows_match_attributes(doc)

	editable_rows = _collect_editable_rows(
		doc, template_editable_map, bool(template), set(removed_template_parameters or ())
	)
	doc.set("specifications", _build_rows(doc, editable_rows, bool(template)))


def sync_template_variants(
	template_name: str, removed_template_parameters: tuple[str, ...] = (), commit_batches: bool = False
):
	with _specifications_sync_context():
		template = frappe.get_doc("Item", template_name)
		if not cint(template.get("has_variants")):
			return

		template_editable_map = _build_editable_map(template.get("specifications") or [])
		start = 0
		while variant_names := frappe.get_all(
			"Item",
			filters={"variant_of": template.name},
			pluck="name",
			order_by="name",
			limit_start=start,
			limit_page_length=VARIANT_BATCH_SIZE,
		):
			for variant_name in variant_names:
				variant = frappe.get_doc("Item", variant_name)
				variant.flags.spec_sync_from_template = True
				sync_item_specifications(variant, removed_template_parameters=removed_template_parameters)
				variant.save(ignore_permissions=True)

			if commit_batches:
				frappe.db.commit()
			start += len(variant_names)


def has_template_sync_source_changes(doc, previous):
	return (
		_attribute_signature(doc) != _attribute_signature(previous)
		or _editable_signature(doc) != _editable_signature(previous)
	)


def enqueue_or_sync_template_variants(template_name: str, removed_template_parameters: tuple[str, ...]):
	variant_count = frappe.db.count("Item", {"variant_of": template_name})
	if not variant_count:
		return

	if variant_count <= VARIANT_SYNC_THRESHOLD:
		sync_template_variants(
			template_name, removed_template_parameters=removed_template_parameters
		)
		return

	frappe.enqueue(
		"sallmeq_customization.customizations.item.specifications_sync.sync_template_variants",
		template_name=template_name,
		removed_template_parameters=removed_template_parameters,
		commit_batches=True,
		queue="long",
		enqueue_after_commit=True,
		job_id=f"item-spec-sync::{template_name}",
		deduplicate=True,
	)


def backfill_items():
	with _specifications_sync_context():
		template_names = frappe.get_all("Item", filters={"has_variants": 1}, pluck="name")
		for template_name in template_names:
			template = frappe.get_doc("Item", template_name)
			template.flags.spec_sync_from_template = True
			sync_item_specifications(template)
			template.save(ignore_permissions=True)
			sync_template_variants(template_name, commit_batches=True)


def get_template_editable_parameters(item_name: str):
	item = frappe.get_cached_doc("Item", item_name)
	template = _get_template(item)
	if not template:
		return {}
	return _build_editable_map(template.get("specifications") or [])


def _collect_editable_rows(doc, template_editable_map, is_variant, removed_template_parameters):
	rows = []
	if is_variant:
		used_parameters = set(template_editable_map)
		for parameter, value in template_editable_map.items():
			rows.append({"parameter": parameter, "value": value, "is_default": 0, "attribute": None})

		for row in doc.get("specifications") or []:
			if cint(row.get("is_default")):
				continue

			parameter = cstr(row.get("parameter")).strip()
			if (
				not parameter
				or parameter in used_parameters
				or parameter in removed_template_parameters
			):
				continue

			rows.append(
				{
					"parameter": parameter,
					"value": cstr(row.get("value") or ""),
					"is_default": 0,
					"attribute": None,
				}
			)
		return rows

	return [
		{"parameter": parameter, "value": value, "is_default": 0, "attribute": None}
		for parameter, value in _build_editable_map(doc.get("specifications") or []).items()
	]


def _build_rows(doc, editable_rows, is_variant):
	rows = []
	for attribute_row in doc.get("attributes") or []:
		attribute = cstr(attribute_row.get("attribute")).strip()
		if not attribute:
			continue

		rows.append(
			{
				"parameter": attribute,
				"value": cstr(attribute_row.get("attribute_value") or "") if is_variant else "",
				"is_default": 1,
				"attribute": attribute,
			}
		)

	for editable_row in editable_rows:
		rows.append(editable_row)

	return rows


def _assert_default_rows_match_attributes(doc):
	if not _should_enforce_immutability_guards(doc):
		return

	previous = doc.get_doc_before_save()
	if not previous:
		return

	current = _default_rows_signature(doc)
	expected = _expected_default_rows(doc)
	if current == expected:
		return

	if _attribute_signature(doc) != _attribute_signature(previous):
		return

	if current != _default_rows_signature(previous):
		frappe.throw(
			_(
				"Specification rows derived from Variant Attributes cannot be edited or deleted manually."
			)
		)


def _assert_variant_template_rows_immutable(doc, template_editable_map):
	if not _should_enforce_immutability_guards(doc):
		return

	previous = doc.get_doc_before_save()
	if not previous:
		return

	if not template_editable_map:
		return

	current = {}
	previous_editable_map = _build_editable_map(previous.get("specifications") or [])
	for row in doc.get("specifications") or []:
		if cint(row.get("is_default")):
			continue
		parameter = cstr(row.get("parameter")).strip()
		if not parameter:
			continue
		if parameter in current:
			frappe.throw(_("Template-driven specification parameter {0} is duplicated.").format(parameter))
		current[parameter] = cstr(row.get("value") or "")

	for parameter in template_editable_map:
		if current.get(parameter) != previous_editable_map.get(parameter):
			frappe.throw(
				_(
					"Template-driven specification rows cannot be edited or deleted on variants."
				)
			)


def _expected_default_rows(doc):
	is_variant = bool(_get_template(doc))
	return {
		(
			cstr(attribute_row.get("attribute")).strip(),
			cstr(attribute_row.get("attribute_value") or "") if is_variant else "",
			cstr(attribute_row.get("attribute")).strip(),
		)
		for attribute_row in (doc.get("attributes") or [])
		if cstr(attribute_row.get("attribute")).strip()
	}


def _default_rows_signature(doc):
	return {
		(
			cstr(row.get("parameter")).strip(),
			cstr(row.get("value") or ""),
			cstr(row.get("attribute") or "").strip(),
		)
		for row in (doc.get("specifications") or [])
		if cint(row.get("is_default"))
	}


def _attribute_signature(doc):
	return tuple(
		(
			cstr(row.get("attribute")).strip(),
			cstr(row.get("attribute_value") or ""),
		)
		for row in (doc.get("attributes") or [])
	)


def _editable_signature(doc):
	return tuple(
		(parameter, value)
		for parameter, value in _build_editable_map(doc.get("specifications") or []).items()
	)


def _build_editable_map(rows):
	editable_rows = {}
	for row in rows:
		if cint(row.get("is_default")):
			continue
		parameter = cstr(row.get("parameter")).strip()
		if not parameter:
			continue
		if parameter in editable_rows:
			frappe.throw(_("Editable specification parameter {0} is duplicated.").format(parameter))
		editable_rows[parameter] = cstr(row.get("value") or "")
	return editable_rows


def _get_template(doc):
	if not doc.get("variant_of"):
		return None
	return frappe.get_cached_doc("Item", doc.variant_of)


def _should_enforce_immutability_guards(doc):
	return not (
		getattr(doc.flags, "spec_sync_from_template", False)
		or bool(getattr(frappe.flags, "in_specifications_sync", False))
		or bool(getattr(frappe.flags, "in_patch", False))
		or bool(getattr(frappe.flags, "in_migrate", False))
		or bool(getattr(frappe.flags, "in_install", False))
	)


@contextmanager
def _specifications_sync_context():
	previous = bool(getattr(frappe.flags, "in_specifications_sync", False))
	frappe.flags.in_specifications_sync = True
	try:
		yield
	finally:
		frappe.flags.in_specifications_sync = previous
