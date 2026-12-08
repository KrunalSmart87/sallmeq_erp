frappe.ui.form.on("Item", {
	setup(frm) {
		$(frm.wrapper).off("grid-row-render.sheetmocspecsync");
		$(frm.wrapper).on("grid-row-render.sheetmocspecsync", (e, grid_row) => {
			if (grid_row?.grid?.df?.fieldname === "attributes") {
				bind_attribute_grid_live_sync(frm);
				schedule_spec_sync(frm);
			}
		});
	},

	refresh(frm) {
		bind_attribute_grid_live_sync(frm);
		frm.toggle_display(["specifications_section", "specifications"], true);
		load_template_parameters(frm).then(() => {
			sync_default_spec_rows(frm);
			set_read_only_rows(frm);
		});
	},

	variant_of(frm) {
		load_template_parameters(frm).then(() => {
			sync_default_spec_rows(frm);
			set_read_only_rows(frm);
		});
	},

	attributes_on_form_rendered(frm) {
		bind_attribute_grid_live_sync(frm);
		schedule_spec_sync(frm);
	},

	attributes_add(frm) {
		schedule_spec_sync(frm);
	},

	attributes_remove(frm) {
		schedule_spec_sync(frm);
	},

	before_specifications_remove(frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		if (!row) {
			return;
		}

		if (cint(row.is_default)) {
			frappe.throw(__("Default specification rows cannot be deleted."));
		}

		if (is_template_row(frm, row)) {
			frappe.throw(__("Template-synced specification rows cannot be deleted on variants."));
		}
	},
});

frappe.ui.form.on("Item Variant Attribute", {
	attribute(frm, cdt, cdn) {
		schedule_spec_sync(frm);
	},

	attribute_value(frm, cdt, cdn) {
		schedule_spec_sync(frm);
	},
});

frappe.ui.form.on("Item Specification Row", {
	form_render(frm, cdt, cdn) {
		set_read_only_row(frm, cdt, cdn);
	},
});

function sync_default_spec_rows(frm) {
	if (frm._syncing_specifications_preview) {
		return;
	}

	if (!frm.doc.variant_of && !cint(frm.doc.has_variants)) {
		return;
	}

	const existing_rows = frm.doc.specifications || [];
	const editable_rows = existing_rows
		.filter((row) => !cint(row.is_default))
		.map((row) => ({
			parameter: row.parameter,
			value: row.value || "",
			is_default: 0,
			attribute: null,
		}));

	const is_variant = Boolean(frm.doc.variant_of);
	const default_rows = (frm.doc.attributes || [])
		.filter((row) => (row.attribute || "").trim())
		.map((row) => ({
			parameter: (row.attribute || "").trim(),
			value: is_variant ? row.attribute_value || "" : "",
			is_default: 1,
			attribute: (row.attribute || "").trim(),
		}));

	frm._syncing_specifications_preview = true;
	try {
		frm.clear_table("specifications");
		[...default_rows, ...editable_rows].forEach((row) => frm.add_child("specifications", row));
		frm.refresh_field("specifications");
	} finally {
		frm._syncing_specifications_preview = false;
	}
}

function bind_attribute_grid_live_sync(frm) {
	const wrapper = frm.fields_dict.attributes?.grid?.wrapper;
	if (!wrapper) {
		return;
	}

	wrapper.off(".sheetmocspecsync");
	wrapper.on("change.sheetmocspecsync", "input, select", () => schedule_spec_sync(frm));
	wrapper.on(
		"click.sheetmocspecsync",
		".grid-add-row, .grid-delete-row, .grid-remove-rows",
		() => schedule_spec_sync(frm)
	);
}

function schedule_spec_sync(frm) {
	clearTimeout(frm._spec_sync_timer);
	frm._spec_sync_timer = setTimeout(() => {
		sync_default_spec_rows(frm);
		set_read_only_rows(frm);
	}, 150);
}

function set_read_only_rows(frm) {
	if (!frm.fields_dict.specifications) {
		return;
	}

	window.setTimeout(() => {
		(frm.doc.specifications || []).forEach((row) => {
			set_read_only_row(frm, row.doctype, row.name);
		});
	}, 0);
}

function set_read_only_row(frm, cdt, cdn) {
	const row = locals[cdt]?.[cdn];
	const grid_row = frm.fields_dict.specifications?.grid?.grid_rows_by_docname?.[cdn];
	if (!row || !grid_row) {
		return;
	}

	const lock_row = cint(row.is_default) || is_template_row(frm, row);
	["parameter", "value"].forEach((fieldname) => {
		grid_row.toggle_editable(fieldname, !lock_row);
	});

	if (lock_row) {
		grid_row.wrapper
			?.find(".grid-delete-row, .btn-open-row, .grid-row-open, .grid-edit-row")
			.hide();
	} else {
		grid_row.wrapper
			?.find(".grid-delete-row, .btn-open-row, .grid-row-open, .grid-edit-row")
			.show();
	}

	grid_row.wrapper?.removeClass("spec-default-row spec-template-row spec-editable-row");
	grid_row.wrapper?.css("background-color", "");
	if (cint(row.is_default)) {
		grid_row.wrapper?.addClass("spec-default-row");
		grid_row.wrapper?.css("background-color", "var(--gray-100)");
	} else if (is_template_row(frm, row)) {
		grid_row.wrapper?.addClass("spec-template-row");
		grid_row.wrapper?.css("background-color", "var(--yellow-50)");
	} else {
		grid_row.wrapper?.addClass("spec-editable-row");
	}
}

function is_template_row(frm, row) {
	if (!frm.doc.variant_of || cint(row.is_default)) {
		return false;
	}
	const parameter = (row.parameter || "").trim();
	if (!parameter) {
		return false;
	}
	return Boolean(frm._template_spec_parameters?.has(parameter));
}

function load_template_parameters(frm) {
	frm._template_spec_parameters = new Set();
	if (!frm.doc.variant_of) {
		return Promise.resolve();
	}

	return frappe
		.call({
			method: "frappe.client.get",
			args: {
				doctype: "Item",
				name: frm.doc.variant_of,
			},
			freeze: false,
		})
		.then((r) => {
			const template_specs = r.message?.specifications || [];
			template_specs.forEach((row) => {
				if (!cint(row.is_default) && row.parameter) {
					frm._template_spec_parameters.add((row.parameter || "").trim());
				}
			});
		});
}
