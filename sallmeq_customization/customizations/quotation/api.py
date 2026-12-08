from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import cstr, flt
from frappe.utils.print_format import download_pdf as frappe_download_pdf

from .excel_export import IMPORT_ERROR, build_quotation_excel
from .quotation import build_specification_description, get_installation_rate
from .quote_builder import build_quote_pdf


SALES_ORDER_CHROME_PRINT_FORMATS = {
	"Sales Order Standard",
	"Sales Order with Item Image",
}


@frappe.whitelist()
def download_sales_order_pdf(
	doctype: str,
	name: str,
	format: str | None = None,
	no_letterhead: bool | int = 0,
	language: str | None = None,
	letterhead: str | None = None,
	pdf_generator: str | None = None,
):
	if doctype == "Sales Order" and format in SALES_ORDER_CHROME_PRINT_FORMATS:
		pdf_generator = "chrome"

	return frappe_download_pdf(
		doctype=doctype,
		name=name,
		format=format,
		no_letterhead=no_letterhead,
		language=language,
		letterhead=letterhead,
		pdf_generator=pdf_generator,
	)


@frappe.whitelist()
def get_specification_description(item_code: str) -> dict:
	"""Return the item description, specifications, and Make for a Quotation row."""
	frappe.has_permission("Item", ptype="read", doc=item_code, throw=True)
	item = frappe.get_cached_doc("Item", item_code)
	item_name = item.get("item_name") or item.name
	description = build_specification_description(item=item, item_name=item_name)
	return {
		"description": description.html,
		"item_description": cstr(item.get("description") or ""),
		"make": cstr(item.get("brand") or ""),
		"installation_rate": flt(get_installation_rate(item_code)),
	}


@frappe.whitelist()
def download_quotation_excel(quotation: str) -> None:
	"""Build and return a Quotation workbook."""
	frappe.has_permission("Quotation", doc=quotation, ptype="read", throw=True)

	if IMPORT_ERROR:
		frappe.throw(_("openpyxl is required to download quotation excel."))

	file_content = build_quotation_excel(quotation)
	frappe.local.response.filename = f"{quotation}.xlsx"
	frappe.local.response.filecontent = file_content
	frappe.local.response.type = "binary"


@frappe.whitelist()
def preview_pdf(name: str) -> None:
	"""Return a rendered and merged quotation PDF as the HTTP response."""
	pdf_bytes = build_quote_pdf(name)
	frappe.local.response.filename = f"{name}.pdf"
	frappe.local.response.filecontent = pdf_bytes
	frappe.local.response.type = "pdf"


@frappe.whitelist()
def send_quote(name: str, recipients: str, subject: str | None = None, message: str | None = None, cc: str | None = None):
	"""Email a rendered quotation PDF and record the send on the quotation."""
	doc = frappe.get_doc("Quotation", name)
	doc.check_permission("email")

	recipient_list = _split_addresses(recipients)
	cc_list = _split_addresses(cc)
	if not recipient_list:
		frappe.throw(_("Please enter at least one recipient email address."))
	for email_address in recipient_list + cc_list:
		_validate_email(email_address)

	pdf_bytes = build_quote_pdf(name)
	email_subject = cstr(subject).strip() or _("Quotation {0}").format(name)
	email_message = cstr(message).strip() or _("Please find attached quotation {0}.").format(name)

	frappe.sendmail(
		recipients=recipient_list,
		cc=cc_list,
		subject=email_subject,
		message=email_message,
		attachments=[{"fname": f"{name}.pdf", "fcontent": pdf_bytes}],
		reference_doctype="Quotation",
		reference_name=name,
	)

	frappe.get_doc(
		{
			"doctype": "Comment",
			"comment_type": "Info",
			"reference_doctype": "Quotation",
			"reference_name": name,
			"content": _("Quote emailed to {0}").format(", ".join(recipient_list)),
		}
	).insert(ignore_permissions=True)
	return {"ok": True}


@frappe.whitelist()
def get_default_recipient(name: str) -> str:
	"""Get the Quotation contact email or the customer's primary contact email."""
	doc = frappe.get_doc("Quotation", name)
	doc.check_permission("read")

	email_address = cstr(doc.get("contact_email")).strip()
	if email_address:
		return email_address

	contact_name = cstr(doc.get("contact_person")).strip()
	if contact_name:
		email_address = cstr(frappe.db.get_value("Contact", contact_name, "email_id")).strip()
		if email_address:
			return email_address

	links = frappe.get_all(
		"Dynamic Link",
		filters={"parenttype": "Contact", "link_doctype": "Customer", "link_name": doc.customer},
		pluck="parent",
	)
	for contact_name in links:
		contact = frappe.db.get_value(
			"Contact",
			contact_name,
			["email_id", "is_primary_contact"],
			as_dict=True,
		)
		if contact and cstr(contact.email_id).strip():
			if contact.is_primary_contact:
				return cstr(contact.email_id).strip()

	for contact_name in links:
		email_address = cstr(frappe.db.get_value("Contact", contact_name, "email_id")).strip()
		if email_address:
			return email_address
	return ""


def _split_addresses(value: str | None) -> list[str]:
	if not value:
		return []
	parts = str(value).replace(";", ",").split(",")
	return [part.strip() for part in parts if part.strip()]


def _validate_email(email_address: str) -> None:
	from frappe.utils import validate_email_address

	if not validate_email_address(email_address):
		frappe.throw(_("Invalid email address: {0}").format(email_address))
