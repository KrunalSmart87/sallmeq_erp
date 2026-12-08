frappe.ui.form.on("Quotation", {
	refresh(frm) {
		ensure_items_grid_preview_styles(frm);
		apply_items_grid_layout(frm);
		bind_items_grid_description_preview(frm);
		refresh_items_grid_description_preview(frm);
		window.setTimeout(() => {
			apply_items_grid_layout(frm);
			refresh_items_grid_description_preview(frm);
		}, 500);
		if (!frm.is_new() && [0, 1].includes(frm.doc.docstatus)) {
			frm.add_custom_button(__("Download Excel"), () => {
				const url =
					"/api/method/sallmeq_customization.customizations.quotation.api.download_quotation_excel" +
					`?quotation=${encodeURIComponent(frm.doc.name)}`;
				window.open(url, "_blank");
			});
		}
		if (!frm.is_new()) {
			frm.add_custom_button(
				__("Preview PDF"),
				() => {
					const url =
						"/api/method/sallmeq_customization.customizations.quotation.api.preview_pdf" +
						`?name=${encodeURIComponent(frm.doc.name)}`;
					window.open(url, "_blank");
				},
				__("Quote Builder")
			);
			frm.add_custom_button(
				__("Email Quote"),
				() => open_quote_email_dialog(frm),
				__("Quote Builder")
			);
		}
	},
});

function open_quote_email_dialog(frm) {
	frappe.call({
		method: "sallmeq_customization.customizations.quotation.api.get_default_recipient",
		args: { name: frm.doc.name },
		callback: (recipientResponse) => {
			const dialog = new frappe.ui.Dialog({
				title: __("Email Quote"),
				fields: [
					{ fieldname: "recipients", label: __("To"), fieldtype: "Data", reqd: 1, default: recipientResponse.message || "" },
					{ fieldname: "cc", label: __("CC"), fieldtype: "Data" },
					{ fieldname: "subject", label: __("Subject"), fieldtype: "Data", reqd: 1, default: __("Quotation {0}", [frm.doc.name]) },
					{ fieldname: "message", label: __("Message"), fieldtype: "Text Editor", default: __("Please find attached quotation {0}.", [frm.doc.name]) },
				],
				primary_action_label: __("Send"),
				primary_action(values) {
					dialog.hide();
					frappe.call({
						method: "sallmeq_customization.customizations.quotation.api.send_quote",
						args: {
							name: frm.doc.name,
							recipients: values.recipients,
							cc: values.cc || "",
							subject: values.subject,
							message: values.message || "",
						},
						freeze: true,
						freeze_message: __("Sending quotation"),
						callback: () => {
							frappe.show_alert({ message: __("Quotation emailed"), indicator: "green" });
							frm.reload_doc();
						},
					});
				},
			});
			dialog.show();
		},
	});
}

frappe.ui.form.on("Quotation Item", {
	item_code(frm, cdt, cdn) {
		const row = locals[cdt]?.[cdn];
		const selected_item = row?.item_code;
		if (!selected_item) {
			return;
		}

		window.setTimeout(() => {
			frappe.call({
				method: "sallmeq_customization.customizations.quotation.api.get_specification_description",
				args: { item_code: selected_item },
				freeze: false,
				callback: (r) => {
					apply_specification_description(frm, cdt, cdn, selected_item, r.message);
					sync_rate(cdt, cdn);
				},
			});
		}, 350);
	},

	supply_rate(frm, cdt, cdn) {
		sync_rate(cdt, cdn);
	},

	installation_rate(frm, cdt, cdn) {
		sync_rate(cdt, cdn);
	},

	form_render(frm, cdt, cdn) {
		apply_items_grid_layout(frm);
	},
});

function apply_specification_description(frm, cdt, cdn, selected_item, payload) {
	const row = locals[cdt]?.[cdn];
	if (!row || row.item_code !== selected_item || !payload?.description) {
		return;
	}

	if (!row.make && payload.make) {
		frappe.model.set_value(cdt, cdn, "make", payload.make);
	}

	const installationRate = flt(payload.installation_rate);
	frappe.model.set_value(cdt, cdn, "installation_rate", installationRate ? installationRate : "");
	frappe.model.set_value(cdt, cdn, "description", payload.description);
	frappe.model.set_value(cdt, cdn, "generated_spec_description", payload.description);
	frm.refresh_field("items");
	refresh_items_grid_description_preview(frm);
}

function sync_rate(cdt, cdn) {
	const row = locals[cdt]?.[cdn];
	if (!row) {
		return;
	}

	if (!(row.supply_rate || "").toString().trim() && flt(row.rate)) {
		frappe.model.set_value(cdt, cdn, "supply_rate", flt(row.rate));
	}

	if (!(row.installation_rate || "").toString().trim()) {
		frappe.model.set_value(cdt, cdn, "installation_rate", 0);
	}

	const supplyRate = flt(row.supply_rate);
	const installationRate = flt(row.installation_rate);
	const rate = supplyRate + installationRate;
	frappe.model.set_value(cdt, cdn, "rate", rate);
}

function bind_items_grid_description_preview(frm) {
	if (frm._quotation_desc_preview_bound) {
		return;
	}

	$(frm.wrapper).off("grid-row-render.quotationdescpreview");
	$(frm.wrapper).on("grid-row-render.quotationdescpreview", (e, grid_row) => {
		if (grid_row?.grid?.df?.fieldname === "items") {
			apply_items_grid_layout(frm);
			render_description_preview_in_item_code(grid_row);
		}
	});
	$(frm.wrapper).off("grid-add-row.quotationdescpreview grid-remove-row.quotationdescpreview");
	$(frm.wrapper).on("grid-add-row.quotationdescpreview grid-remove-row.quotationdescpreview", () => {
		window.setTimeout(() => refresh_items_grid_description_preview(frm), 50);
	});
	frm._quotation_desc_preview_bound = true;
}

function refresh_items_grid_description_preview(frm) {
	const itemsGrid = frm.fields_dict.items?.grid;
	if (!itemsGrid?.grid_rows?.length) {
		return;
	}

	itemsGrid.grid_rows.forEach((gridRow) => render_description_preview_in_item_code(gridRow));
}

function render_description_preview_in_item_code(gridRow) {
	if (!gridRow?.doc) {
		return;
	}

	const $itemCodeWrapper =
		$(gridRow?.columns?.item_code?.field_area || [])
			.add($(gridRow?.columns?.item_code?.$wrapper || []))
			.add(gridRow.wrapper?.find('[data-fieldname="item_code"] .static-area') || []);
	if (!$itemCodeWrapper.length) {
		return;
	}

	$itemCodeWrapper.find(".quotation-item-desc-preview").remove();

	const descriptionPreview = get_description_preview(gridRow.doc.description);
	if (!descriptionPreview) {
		return;
	}

	$itemCodeWrapper.append(
		`<div class="quotation-item-desc-preview" style="white-space: pre-line;">${frappe.utils.escape_html(descriptionPreview)}</div>`
	);
	$itemCodeWrapper.css({ "min-width": "360px", "white-space": "normal" });

	const specLineCount = descriptionPreview.split("\n").length;
	const rowHeight = Math.max(74, 46 + specLineCount * 20);
	gridRow.wrapper?.css("min-height", `${rowHeight}px`);
	gridRow.wrapper?.find(".data-row").css("min-height", `${rowHeight}px`);
}

function get_description_preview(descriptionHtml) {
	if (!descriptionHtml) {
		return "";
	}

	const normalized = String(descriptionHtml)
		.replace(/<br\s*\/?>/gi, "\n")
		.replace(/<\/p>/gi, "\n")
		.replace(/<\/div>/gi, "\n");
	const text = $("<div>").html(normalized).text();
	const lines = text
		.split("\n")
		.map((line) => line.trim())
		.filter(Boolean)
		.filter((line) => line !== "Table");
	if (!lines.length) {
		return "";
	}

	const candidateLines = lines.slice(1);
	if (!candidateLines.length) {
		return "";
	}

	const specLines = candidateLines
		.map((line) => line.replace(/\s*:\s*/g, ": ").trim())
		.map((line) => line.replace(/^•\s*/, "").trim())
		.filter(Boolean);
	return specLines.map((line) => `• ${line}`).join("\n");
}

function apply_items_grid_layout(frm) {
	const itemsGrid = frm.fields_dict.items?.grid;
	if (!itemsGrid) {
		return;
	}

	itemsGrid.update_docfield_property("item_code", "columns", 2);
	itemsGrid.grid_rows?.forEach((gridRow) => {
		gridRow.wrapper?.find('[data-fieldname="item_code"]').css({
			"white-space": "normal",
		});
		gridRow.wrapper?.css("height", "auto");
	});
}

function ensure_items_grid_preview_styles(frm) {
	if (frm._quotation_preview_styles_added) {
		return;
	}

	$(frm.wrapper).addClass("quotation-spec-preview-enabled");
	if (!document.getElementById("quotation-spec-preview-style")) {
		$(
			`<style id="quotation-spec-preview-style">
				.quotation-spec-preview-enabled .form-grid,
				.quotation-spec-preview-enabled .form-grid .grid-body,
				.quotation-spec-preview-enabled .form-grid .grid-body .rows,
				.quotation-spec-preview-enabled .form-grid .grid-heading-row,
				.quotation-spec-preview-enabled .form-grid .grid-row {
					width: 100% !important;
					max-width: 100% !important;
					min-width: 0 !important;
					height: auto !important;
					overflow: auto !important;
				}
				.quotation-spec-preview-enabled .form-grid .grid-row .data-row {
					height: auto !important;
				}
				.quotation-spec-preview-enabled .form-grid .grid-row .data-row .col {
					align-self: stretch;
				}
				.quotation-spec-preview-enabled .form-grid .grid-row [data-fieldname="item_code"] .static-area {
					white-space: normal !important;
					overflow: visible !important;
					text-overflow: unset !important;
				}
				.quotation-spec-preview-enabled .form-grid [data-fieldname="item_code"] {
					flex: 1 1 auto !important;
					min-width: auto !important;
					max-width: none !important;
				}
				.quotation-spec-preview-enabled .form-grid .grid-heading-row {
					background: var(--card-bg, #fff) !important;
				}
				.quotation-spec-preview-enabled .quotation-item-desc-preview {
					display: block;
					margin: 5px 4px 6px 0;
					line-height: 1.55;
					font-size: 12px;
					font-weight: 400;
					color: var(--text-color, #36414c);
					padding: 2px 6px 4px 0;
					pointer-events: none;
				}
			</style>`
		).appendTo("head");
	}

	frm._quotation_preview_styles_added = true;
}
