from __future__ import annotations

from dataclasses import dataclass

import frappe
from frappe.utils import cstr, escape_html, flt


@dataclass
class SpecDescription:
	html: str
	lines: list[str]


INSTALLATION_PRICE_LIST = "Installation"


def validate(doc, _event=None):
	_set_default_quote_template(doc)
	_validate_quote_documents(doc)
	previous_doc = doc.get_doc_before_save()
	previous_rows = {row.name: row for row in (previous_doc.get("items") or [])} if previous_doc else {}

	for row in doc.get("items") or []:
		if not row.get("item_code"):
			continue

		item = frappe.get_cached_doc("Item", row.item_code)
		_sync_make(row, item)
		_sync_installation_rate(row)
		_sync_rate(row)

		description = build_specification_description(
			item=item,
			item_name=row.get("item_name") or item.get("item_name") or item.name,
		)
		generated_description = description.html

		current_description = cstr(row.get("description") or "")
		previous_row = previous_rows.get(row.name)
		previous_generated = cstr(previous_row.get("generated_spec_description") or "") if previous_row else ""
		if should_replace_description(
			current_description=current_description,
			item_description=cstr(item.get("description") or ""),
			generated_description=generated_description,
			previous_generated_description=previous_generated,
		):
			row.description = generated_description

		row.generated_spec_description = generated_description


def set_default_quote_template(doc, _event=None) -> None:
	"""Set the default Quote Template before a new Quotation is inserted."""
	_set_default_quote_template(doc)


def _validate_quote_documents(doc) -> None:
	for row in doc.get("quote_documents") or []:
		document = cstr(row.get("document")).strip()
		if not document:
			continue
		if not document.lower().split("?", 1)[0].endswith(".pdf"):
			frappe.throw(
				_("Document {0} must be a PDF to append it to the quotation PDF.").format(
					row.get("title") or document
				)
			)


def _set_default_quote_template(doc):
	if cstr(doc.get("quote_template")).strip():
		return
	default_template = frappe.db.get_value("Quote Template", {"is_default": 1}, "name")
	if default_template:
		doc.quote_template = default_template


def build_specification_description(item, item_name: str | None = None) -> SpecDescription:
	item_name = cstr(item_name or item.get("item_name") or item.name).strip()
	lines = [item_name] if item_name else []
	seen_specs: set[tuple[str, str]] = set()

	for row in item.get("specifications") or []:
		parameter = cstr(row.get("parameter")).strip()
		value = cstr(row.get("value") or row.get("values") or "").strip()
		if not parameter or not value:
			continue
		spec_key = (parameter, value)
		if spec_key in seen_specs:
			continue
		seen_specs.add(spec_key)
		lines.append(f"{parameter}: {value}")

	for row in item.get("attributes") or []:
		parameter = cstr(row.get("attribute")).strip()
		value = cstr(row.get("attribute_value") or "").strip()
		if not parameter or not value:
			continue
		spec_key = (parameter, value)
		if spec_key in seen_specs:
			continue
		seen_specs.add(spec_key)
		lines.append(f"{parameter}: {value}")

	html_lines = [f"<b>{escape_html(lines[0])}</b>"] if lines else []
	if item_name:
		html_lines.extend(f"&#8226; {escape_html(line)}" for line in lines[1:])
	else:
		html_lines.extend(f"&#8226; {escape_html(line)}" for line in lines)
	return SpecDescription(html="<br>".join(html_lines), lines=lines)


def should_replace_description(
	current_description: str,
	item_description: str,
	generated_description: str,
	previous_generated_description: str = "",
):
	return (
		not current_description.strip()
		or current_description == item_description
		or current_description == generated_description
		or (previous_generated_description and current_description == previous_generated_description)
	)


def _sync_make(row, item):
	if not cstr(row.get("make")).strip():
		row.make = cstr(item.get("brand") or "")


def _sync_installation_rate(row):
	if cstr(row.get("installation_rate")).strip():
		return
	installation_rate = get_installation_rate(row.get("item_code"))
	if installation_rate:
		row.installation_rate = installation_rate


def get_installation_rate(item_code: str | None) -> float:
	if not cstr(item_code).strip():
		return 0.0

	item_prices = frappe.get_all(
		"Item Price",
		filters={
			"item_code": item_code,
			"price_list": INSTALLATION_PRICE_LIST,
			"selling": 1,
		},
		fields=["price_list_rate"],
		order_by="valid_from desc, modified desc, creation desc",
		limit=1,
	)
	if not item_prices:
		return 0.0
	return flt(item_prices[0].get("price_list_rate"))


def _sync_rate(row):
	supply_rate = flt(row.get("supply_rate"))
	installation_rate = flt(row.get("installation_rate"))
	if not cstr(row.get("supply_rate")).strip() and flt(row.get("rate")):
		row.supply_rate = flt(row.get("rate"))
		supply_rate = flt(row.get("supply_rate"))
	if not cstr(row.get("installation_rate")).strip():
		row.installation_rate = 0
		installation_rate = 0

	row.rate = supply_rate + installation_rate
