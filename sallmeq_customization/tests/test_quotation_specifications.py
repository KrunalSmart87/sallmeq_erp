from __future__ import annotations

from unittest import TestCase
from unittest.mock import patch

import frappe

from sallmeq_customization.customizations.quotation.quotation import (
	_sync_installation_rate,
	_sync_rate,
	build_specification_description,
	get_installation_rate,
	should_replace_description,
)


class TestQuotationSpecifications(TestCase):
	def test_build_description_from_all_spec_rows(self):
		item = frappe._dict(
			specifications=[
				frappe._dict(parameter="Thickness", values="3 mm", is_default=1),
				frappe._dict(parameter="Finish", value="Mirror", is_default=0),
			],
		)

		description = build_specification_description(item, item_name="AC Unit")
		self.assertEqual(
			description.html,
			"<b>AC Unit</b><br>&#8226; Thickness: 3 mm<br>&#8226; Finish: Mirror",
		)
		self.assertEqual(
			description.lines,
			["AC Unit", "Thickness: 3 mm", "Finish: Mirror"],
		)

	def test_build_description_falls_back_to_variant_attributes(self):
		item = frappe._dict(
			specifications=[],
			attributes=[
				frappe._dict(attribute="Brand", attribute_value="LG"),
				frappe._dict(attribute="Color", attribute_value="White"),
				frappe._dict(attribute="Tonnage", attribute_value="1.5 kg"),
			],
		)

		description = build_specification_description(item, item_name="AC Unit")
		self.assertEqual(
			description.html,
			"<b>AC Unit</b><br>&#8226; Brand: LG<br>&#8226; Color: White<br>&#8226; Tonnage: 1.5 kg",
		)
		self.assertEqual(
			description.lines,
			["AC Unit", "Brand: LG", "Color: White", "Tonnage: 1.5 kg"],
		)

	def test_preserve_manual_description(self):
		self.assertFalse(
			should_replace_description(
				current_description="Manual custom description",
				item_description="Standard item description",
				generated_description="Thickness: 3 mm",
			)
		)

	def test_get_installation_rate_from_installation_price_list(self):
		with patch(
			"sallmeq_customization.customizations.quotation.quotation.frappe.get_all",
			return_value=[frappe._dict(price_list_rate=2000)],
		):
			self.assertEqual(get_installation_rate("AC001"), 2000)

	def test_sync_rate_uses_existing_rate_as_supply_base(self):
		row = frappe._dict(supply_rate="", installation_rate=2000, rate=30000)
		_sync_rate(row)
		self.assertEqual(row.supply_rate, 30000)
		self.assertEqual(row.rate, 32000)

	def test_sync_installation_rate_skips_when_no_installation_price(self):
		row = frappe._dict(item_code="AC001", installation_rate="")
		with patch(
			"sallmeq_customization.customizations.quotation.quotation.get_installation_rate",
			return_value=0,
		):
			_sync_installation_rate(row)
		self.assertEqual(row.get("installation_rate"), "")
		self.assertTrue(
			should_replace_description(
				current_description="",
				item_description="Standard item description",
				generated_description="Thickness: 3 mm",
			)
		)
