from __future__ import annotations

from contextlib import contextmanager

import frappe

from sallmeq_customization.customizations.item.specifications_sync import backfill_items


def execute():
	with _patch_context():
		backfill_items()


@contextmanager
def _patch_context():
	previous = bool(getattr(frappe.flags, "in_patch", False))
	frappe.flags.in_patch = True
	try:
		yield
	finally:
		frappe.flags.in_patch = previous
