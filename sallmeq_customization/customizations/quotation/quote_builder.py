from __future__ import annotations

from io import BytesIO
from pathlib import Path

import frappe
from frappe import _
from frappe.utils import cstr, flt, money_in_words

from .quotation import build_specification_description

try:
	from pypdf import PdfReader, PdfWriter
except ImportError:
	PdfReader = None
	PdfWriter = None


def build_quote_pdf(name: str) -> bytes:
	"""Build a Quotation PDF and append configured PDF attachments."""
	doc = frappe.get_doc("Quotation", name)
	doc.check_permission("read")

	tpl = frappe.get_doc("Quote Template", doc.quote_template) if cstr(doc.get("quote_template")).strip() else None
	template_context = _build_template_context(doc, tpl)
	html = frappe.render_template(_get_template_html(), template_context)
	from frappe.utils.pdf import get_pdf

	pdf_bytes = get_pdf(html)
	if not tpl and not cstr(doc.get("quote_documents")).strip():
		return pdf_bytes

	if PdfWriter is None:
		frappe.log_error(_("pypdf is not installed; PDF attachments were skipped."), "Quote Builder")
		return pdf_bytes

	merged = PdfWriter()
	for page in PdfReader(BytesIO(pdf_bytes)).pages:
		merged.add_page(page)

	document_rows = []
	if tpl:
		document_rows.extend(tpl.get("documents") or [])
	document_rows.extend(doc.get("quote_documents") or [])

	for row in document_rows:
		if not row.get("append_to_pdf") or not cstr(row.get("document")).strip():
			continue
		file_url = cstr(row.document).strip()
		if not file_url.lower().split("?", 1)[0].endswith(".pdf"):
			continue
		try:
			file_doc = _get_file_doc(file_url)
			if not file_doc:
				continue
			file_bytes = file_doc.get_content()
			reader = PdfReader(BytesIO(file_bytes))
			for page in reader.pages:
				merged.add_page(page)
		except Exception as exc:
			frappe.log_error(
				frappe.as_json(
					{
						"quotation": name,
						"file_url": file_url,
						"error": cstr(exc),
					}
				),
				"Quote Builder PDF merge",
			)

	output = BytesIO()
	merged.write(output)
	return output.getvalue()


def sync_quote_builder_print_format() -> None:
	"""Create or update the Quote Builder print format idempotently."""
	html = _get_template_html()
	existing = frappe.db.get_value("Print Format", {"name": "Quote Builder", "doc_type": "Quotation"}, "name")
	values = {
		"doc_type": "Quotation",
		"module": "Sallmeq ERP",
		"custom_format": 1,
		"print_format_type": "Jinja",
		"html": html,
		"disabled": 0,
		"standard": "No",
	}
	if existing:
		doc = frappe.get_doc("Print Format", existing)
		doc.update(values)
		doc.save(ignore_permissions=True)
		return

	doc = frappe.get_doc({"doctype": "Print Format", "name": "Quote Builder", **values})
	doc.insert(ignore_permissions=True)


def _get_template_html() -> str:
	template_path = Path(__file__).resolve().parents[2] / "templates" / "quote_builder" / "quote.html"
	return template_path.read_text(encoding="utf-8")


def _build_template_context(doc, tpl) -> dict:
	intro_source = cstr(doc.get("quote_intro_override")).strip()
	if not intro_source and tpl:
		intro_source = cstr(tpl.get("intro")).strip()

	terms_source = cstr(doc.get("terms")).strip()
	if cstr(doc.get("quote_terms_override")).strip():
		terms_source = cstr(doc.quote_terms_override).strip()
	elif tpl and cstr(tpl.get("terms")).strip():
		terms_source = cstr(tpl.terms).strip()

	intro_html = frappe.render_template(intro_source, {"doc": doc}) if intro_source else ""
	terms_html = frappe.render_template(terms_source, {"doc": doc}) if terms_source else ""

	show_specifications = not tpl or cint(tpl.get("show_specifications"))
	show_item_images = bool(tpl and cint(tpl.get("show_item_images")))
	quote_items = []
	for row in doc.get("items") or []:
		item_name = cstr(row.get("item_name") or row.get("item_code"))
		specifications = []
		if show_specifications and row.get("item_code"):
			item = frappe.get_cached_doc("Item", row.item_code)
			description = build_specification_description(item=item, item_name=item_name)
			for line in description.lines[1:]:
				if ":" in line:
					parameter, value = line.split(":", 1)
					specifications.append({"parameter": parameter.strip(), "value": value.strip()})

		supply_rate = flt(row.get("supply_rate"))
		if not supply_rate and not cstr(row.get("supply_rate")).strip():
			supply_rate = flt(row.get("rate"))
		installation_rate = flt(row.get("installation_rate"))
		amount = (supply_rate + installation_rate) * flt(row.get("qty"))
		item_image = ""
		if show_item_images:
			item_image = cstr(frappe.db.get_value("Item", row.item_code, "image") or "")
		quote_items.append(
			{
				"item_name": item_name,
				"make": cstr(row.get("make") or ""),
				"item_image": item_image,
				"qty": row.get_formatted("qty"),
				"uom": cstr(row.get("uom") or ""),
				"supply_rate": row.get_formatted("supply_rate")
				if cstr(row.get("supply_rate")).strip()
				else row.get_formatted("rate"),
				"amount": row.get_formatted("amount")
				if cstr(row.get("amount")).strip()
				else frappe.utils.fmt_money(amount, currency=doc.get("currency")),
				"specifications": specifications,
			}
		)

	letter_head_html = ""
	if tpl and cstr(tpl.get("letter_head")).strip():
		letter_head = frappe.get_cached_doc("Letter Head", tpl.letter_head)
		letter_head_html = cstr(letter_head.get("content") or "")

	net_total = row_formatted(doc, "net_total")
	taxes_total = row_formatted(doc, "total_taxes_and_charges")
	grand_total = row_formatted(doc, "grand_total")
	grand_total_in_words = cstr(doc.get("in_words") or money_in_words(doc.grand_total, doc.currency))

	return {
		"doc": doc,
		"tpl": tpl,
		"intro_html": intro_html,
		"terms_html": terms_html,
		"letter_head_html": letter_head_html,
		"custom_css": cstr(tpl.get("custom_css") or "") if tpl else "",
		"show_specifications": show_specifications,
		"show_item_images": show_item_images,
		"quote_items": quote_items,
		"net_total": net_total,
		"taxes_total": taxes_total,
		"grand_total": grand_total,
		"grand_total_in_words": grand_total_in_words,
	}


def row_formatted(doc, fieldname: str) -> str:
	"""Return a formatted currency value for a Quotation field."""
	return doc.get_formatted(fieldname)


def _get_file_doc(file_url: str):
	try:
		return frappe.get_doc("File", {"file_url": file_url})
	except Exception as exc:
		frappe.log_error(
			frappe.as_json({"file_url": file_url, "error": cstr(exc)}),
			"Quote Builder file lookup",
		)
		return None


def cint(value) -> int:
	return 1 if cstr(value).strip() in {"1", "True", "true"} else 0
