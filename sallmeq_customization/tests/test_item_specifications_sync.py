from __future__ import annotations

from unittest import TestCase

import frappe

from sallmeq_customization.customizations.item.specifications_sync import (
	_assert_variant_template_rows_immutable,
)


class _FakeItemDoc:
	def __init__(self, specifications, previous=None):
		self.specifications = specifications
		self.flags = frappe._dict()
		self._previous = previous

	def get(self, key, default=None):
		return getattr(self, key, default)

	def get_doc_before_save(self):
		return self._previous


class TestItemSpecificationsSync(TestCase):
	def test_variant_guard_ignores_unchanged_rows(self):
		previous = _FakeItemDoc([frappe._dict(parameter="Finish", value="Matte", is_default=0)])
		current = _FakeItemDoc(
			[frappe._dict(parameter="Finish", value="Matte", is_default=0)], previous=previous
		)

		_assert_variant_template_rows_immutable(current, {"Finish": "Mirror"})

	def test_variant_guard_blocks_user_tampering(self):
		previous = _FakeItemDoc([frappe._dict(parameter="Finish", value="Matte", is_default=0)])
		current = _FakeItemDoc(
			[frappe._dict(parameter="Finish", value="Mirror", is_default=0)], previous=previous
		)

		with self.assertRaises(frappe.ValidationError):
			_assert_variant_template_rows_immutable(current, {"Finish": "Matte"})
