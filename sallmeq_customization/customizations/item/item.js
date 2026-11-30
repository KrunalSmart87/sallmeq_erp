frappe.ui.form.on("Item", {
	refresh(frm) {
		load_template_parameters(frm).then(() => {
			set_read_only_rows(frm);
		});
	},

	variant_of(frm) {
		load_template_parameters(frm).then(() => {
			set_read_only_rows(frm);
		});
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

frappe.ui.form.on("Item Specification Row", {
	form_render(frm, cdt, cdn) {
		set_read_only_row(frm, cdt, cdn);
	},
});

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
		grid_row.wrapper?.find(".grid-delete-row").hide();
	} else {
		grid_row.wrapper?.find(".grid-delete-row").show();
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
