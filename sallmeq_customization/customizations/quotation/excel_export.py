from __future__ import annotations

import json
import os
from collections import defaultdict
from datetime import date
from io import BytesIO

import frappe
from frappe.utils import cstr, flt, formatdate, getdate, money_in_words, strip_html

from .quotation import build_specification_description

try:
	from openpyxl import Workbook
	from openpyxl.drawing.image import Image as XLImage
	from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
except ImportError as exc:
	Workbook = None
	IMPORT_ERROR = exc
else:
	IMPORT_ERROR = None


INDIAN_NUMBER_FORMAT = "#,##,##0.00"


def build_quotation_excel(quotation_name: str) -> bytes:
	if Workbook is None:
		raise IMPORT_ERROR

	doc = frappe.get_doc("Quotation", quotation_name)
	wb = Workbook()
	ws = wb.active
	ws.title = "Quotation"

	_set_column_widths(ws)
	styles = _styles()
	row_no = 1

	_set_title(ws, row_no, doc, styles)
	row_no += 1
	row_no = _set_company_header(ws, row_no, doc, styles)
	row_no = _set_customer_header(ws, row_no + 1, doc, styles)
	row_no += 1

	sectioned_items = _group_items_by_section(doc)
	row_no = _set_table_headers(ws, row_no, styles)
	row_no += 2

	serial_no = 1
	total_before_tax = 0.0
	total_gst = 0.0
	for section_title, items in sectioned_items:
		ws.merge_cells(start_row=row_no, start_column=1, end_row=row_no, end_column=11)
		cell = ws.cell(row=row_no, column=1, value=section_title)
		cell.font = styles["section_font"]
		cell.fill = styles["section_fill"]
		cell.alignment = styles["left_middle"]
		_apply_row_border(ws, row_no, styles["border"])
		row_no += 1

		for item_row in items:
			item_doc = frappe.get_cached_doc("Item", item_row.item_code) if item_row.item_code else None
			description = (
				build_specification_description(item=item_doc, item_name=item_row.item_name).lines
				if item_doc
				else [cstr(item_row.item_name or "")]
			)
			description_text = "\n".join(filter(None, description))

			qty = flt(item_row.qty)
			supply_rate = flt(item_row.get("supply_rate"))
			installation_rate = flt(item_row.get("installation_rate"))
			supply_amount = qty * supply_rate
			installation_amount = qty * installation_rate
			base_amount = supply_amount + installation_amount
			gst_percent = _get_gst_percent(item_row)
			gst_amount = (base_amount * gst_percent) / 100
			amount_with_gst = base_amount + gst_amount

			total_before_tax += base_amount
			total_gst += gst_amount

			values = [
				serial_no,
				description_text,
				cstr(item_row.get("make") or item_row.get("brand") or ""),
				qty,
				cstr(item_row.uom or ""),
				supply_rate,
				supply_amount,
				installation_rate,
				installation_amount,
				f"{gst_percent:.2f}%",
				amount_with_gst,
			]

			for col_no, value in enumerate(values, start=1):
				cell = ws.cell(row=row_no, column=col_no, value=value)
				cell.border = styles["border"]
				cell.font = styles["body_font"]
				if col_no == 2:
					cell.alignment = styles["desc_alignment"]
				elif col_no in {1, 3, 5, 10}:
					cell.alignment = styles["center_middle"]
				else:
					cell.alignment = styles["right_middle"]
					if col_no in {4, 6, 7, 8, 9, 11}:
						cell.number_format = INDIAN_NUMBER_FORMAT

			ws.row_dimensions[row_no].height = max(22, 16 * len(description))
			row_no += 1
			serial_no += 1

	grand_total = total_before_tax + total_gst
	row_no += 1
	row_no = _write_totals(ws, row_no, total_before_tax, total_gst, grand_total, doc, styles)
	row_no = _write_terms(ws, row_no + 1, doc, styles)

	file_buffer = BytesIO()
	wb.save(file_buffer)
	return file_buffer.getvalue()


def _styles():
	border = Border(
		left=Side(style="thin"),
		right=Side(style="thin"),
		top=Side(style="thin"),
		bottom=Side(style="thin"),
	)
	return {
		"title_font": Font(name="Calibri", size=13, bold=True, color="FFFFFF"),
		"title_fill": PatternFill(fill_type="solid", fgColor="0F2942"),
		"section_font": Font(name="Calibri", size=11, bold=True),
		"section_fill": PatternFill(fill_type="solid", fgColor="FDE9EF"),
		"header_font": Font(name="Calibri", size=11, bold=True),
		"header_fill": PatternFill(fill_type="solid", fgColor="D9E1F2"),
		"body_font": Font(name="Calibri", size=11),
		"bold_font": Font(name="Calibri", size=11, bold=True),
		"border": border,
		"center_middle": Alignment(horizontal="center", vertical="center", wrap_text=True),
		"left_middle": Alignment(horizontal="left", vertical="center", wrap_text=True),
		"right_middle": Alignment(horizontal="right", vertical="center", wrap_text=True),
		"desc_alignment": Alignment(horizontal="left", vertical="top", wrap_text=True),
	}


def _set_column_widths(ws):
	widths = {1: 6, 2: 60, 3: 16, 4: 10, 5: 10, 6: 14, 7: 14, 8: 16, 9: 16, 10: 10, 11: 18}
	for col, width in widths.items():
		ws.column_dimensions[_column_name(col)].width = width


def _set_title(ws, row_no, doc, styles):
	ws.merge_cells(start_row=row_no, start_column=1, end_row=row_no, end_column=11)
	title_cell = ws.cell(row=row_no, column=1, value=cstr(doc.get("title") or doc.name))
	title_cell.font = styles["title_font"]
	title_cell.fill = styles["title_fill"]
	title_cell.alignment = styles["center_middle"]
	_apply_row_border(ws, row_no, styles["border"])


def _set_company_header(ws, row_no, doc, styles):
	company = frappe.get_cached_doc("Company", doc.company)
	company_contact = "\n".join(
		filter(
			None,
			[
				cstr(company.get("phone_no") or ""),
				cstr(company.get("email") or ""),
			],
		)
	)
	ws.merge_cells(start_row=row_no, start_column=8, end_row=row_no + 2, end_column=11)
	contact_cell = ws.cell(row=row_no, column=8, value=company_contact)
	contact_cell.font = styles["body_font"]
	contact_cell.alignment = styles["right_middle"]
	_apply_box_border(ws, row_no, row_no + 2, 8, 11, styles["border"])

	_add_logo(ws, company, row_no)
	return row_no + 3


def _set_customer_header(ws, row_no, doc, styles):
	ws.cell(row=row_no, column=1, value="To,").font = styles["bold_font"]
	ws.merge_cells(start_row=row_no + 1, start_column=1, end_row=row_no + 3, end_column=6)
	customer_block = "\n".join(
		filter(
			None,
			[
				cstr(doc.get("customer_name") or doc.get("party_name") or ""),
				strip_html(cstr(doc.get("address_display") or "")),
			],
		)
	)
	customer_cell = ws.cell(row=row_no + 1, column=1, value=customer_block)
	customer_cell.alignment = styles["left_middle"]
	customer_cell.font = styles["body_font"]

	formatted_date = _format_quote_date(doc.transaction_date)
	ws.merge_cells(start_row=row_no, start_column=8, end_row=row_no, end_column=11)
	ws.cell(row=row_no, column=8, value=f"Date: {formatted_date}").alignment = styles["right_middle"]
	ws.merge_cells(start_row=row_no + 1, start_column=8, end_row=row_no + 1, end_column=11)
	ws.cell(row=row_no + 1, column=8, value=f"Quote No: {doc.name}").alignment = styles["right_middle"]
	return row_no + 4


def _set_table_headers(ws, row_no, styles):
	ws.merge_cells(start_row=row_no, start_column=6, end_row=row_no, end_column=7)
	ws.merge_cells(start_row=row_no, start_column=8, end_row=row_no, end_column=9)
	ws.cell(row=row_no, column=6, value="Supply")
	ws.cell(row=row_no, column=8, value="Installation")
	for col_no in range(1, 12):
		cell = ws.cell(row=row_no, column=col_no)
		cell.font = styles["header_font"]
		cell.fill = styles["header_fill"]
		cell.alignment = styles["center_middle"]
		cell.border = styles["border"]

	headers = [
		"S/N",
		"Description",
		"Make",
		"Qty",
		"Unit",
		"Supply Rate",
		"Supply Amount",
		"Installation Rate",
		"Installation Amount",
		"GST",
		"Amount with GST",
	]
	for col_no, header in enumerate(headers, start=1):
		cell = ws.cell(row=row_no + 1, column=col_no, value=header)
		cell.font = styles["header_font"]
		cell.fill = styles["header_fill"]
		cell.alignment = styles["center_middle"]
		cell.border = styles["border"]
	return row_no


def _group_items_by_section(doc):
	grouped = defaultdict(list)
	sequence = []
	for item in doc.get("items") or []:
		section_title = cstr(item.get("section_title")).strip() or "Items"
		if section_title not in grouped:
			sequence.append(section_title)
		grouped[section_title].append(item)
	return [(section, grouped[section]) for section in sequence]


def _get_gst_percent(item_row):
	item_tax_rate = cstr(item_row.get("item_tax_rate") or "")
	if item_tax_rate:
		try:
			tax_map = json.loads(item_tax_rate)
		except json.JSONDecodeError:
			tax_map = {}
		rates = [flt(rate) for rate in tax_map.values()]
		if rates:
			return max(rates)

	item_tax_template = item_row.get("item_tax_template")
	if item_tax_template:
		rates = frappe.get_all(
			"Item Tax Template Detail",
			filters={"parent": item_tax_template},
			pluck="tax_rate",
		)
		if rates:
			return max(flt(rate) for rate in rates)

	return 0.0


def _write_totals(ws, row_no, total_before_tax, total_gst, grand_total, doc, styles):
	total_rows = [
		("Total", total_before_tax),
		("GST Total", total_gst),
		("Grand Total", grand_total),
	]
	for label, amount in total_rows:
		ws.merge_cells(start_row=row_no, start_column=1, end_row=row_no, end_column=10)
		label_cell = ws.cell(row=row_no, column=1, value=label)
		label_cell.font = styles["bold_font"]
		label_cell.alignment = styles["right_middle"]
		amount_cell = ws.cell(row=row_no, column=11, value=amount)
		amount_cell.font = styles["bold_font"]
		amount_cell.number_format = INDIAN_NUMBER_FORMAT
		amount_cell.alignment = styles["right_middle"]
		_apply_row_border(ws, row_no, styles["border"])
		row_no += 1

	amount_in_words = money_in_words(grand_total, cstr(doc.get("currency") or "INR"))
	ws.merge_cells(start_row=row_no, start_column=1, end_row=row_no, end_column=11)
	words_cell = ws.cell(row=row_no, column=1, value=f"Amount in Words: {amount_in_words}")
	words_cell.font = styles["bold_font"]
	words_cell.alignment = styles["left_middle"]
	_apply_row_border(ws, row_no, styles["border"])
	return row_no + 1


def _write_terms(ws, row_no, doc, styles):
	ws.merge_cells(start_row=row_no, start_column=1, end_row=row_no, end_column=11)
	terms_title = ws.cell(row=row_no, column=1, value="Terms")
	terms_title.font = styles["bold_font"]
	terms_title.alignment = styles["left_middle"]
	_apply_row_border(ws, row_no, styles["border"])

	terms = strip_html(cstr(doc.get("terms") or ""))
	ws.merge_cells(start_row=row_no + 1, start_column=1, end_row=row_no + 3, end_column=11)
	terms_cell = ws.cell(row=row_no + 1, column=1, value=terms)
	terms_cell.font = styles["body_font"]
	terms_cell.alignment = styles["left_middle"]
	_apply_box_border(ws, row_no + 1, row_no + 3, 1, 11, styles["border"])
	return row_no + 4


def _add_logo(ws, company, row_no):
	logo_url = cstr(company.get("company_logo") or company.get("logo") or "")
	if not logo_url:
		return

	logo_path = _resolve_logo_path(logo_url)
	if not logo_path or not os.path.exists(logo_path):
		return

	image = XLImage(logo_path)
	image.height = 65
	image.width = 160
	ws.add_image(image, f"A{row_no}")


def _resolve_logo_path(logo_url):
	if logo_url.startswith("/private/files/"):
		return frappe.get_site_path("private", "files", os.path.basename(logo_url))
	if logo_url.startswith("/files/"):
		return frappe.get_site_path("public", "files", os.path.basename(logo_url))
	return None


def _format_quote_date(value):
	quote_date = getdate(value) if value else date.today()
	return f"{_ordinal(quote_date.day)} {formatdate(quote_date, 'MMMM, yyyy')}"


def _ordinal(number: int):
	if 10 <= number % 100 <= 20:
		suffix = "th"
	else:
		suffix = {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
	return f"{number}{suffix}"


def _column_name(index):
	name = ""
	while index > 0:
		index, remainder = divmod(index - 1, 26)
		name = chr(65 + remainder) + name
	return name


def _apply_row_border(ws, row_no, border):
	for col_no in range(1, 12):
		ws.cell(row=row_no, column=col_no).border = border


def _apply_box_border(ws, start_row, end_row, start_col, end_col, border):
	for row_no in range(start_row, end_row + 1):
		for col_no in range(start_col, end_col + 1):
			ws.cell(row=row_no, column=col_no).border = border
