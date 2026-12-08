from __future__ import annotations

CUSTOM_FIELDS = {
	"Quotation": [
		{
			"fieldname": "quote_builder_section",
			"label": "Quote Builder",
			"fieldtype": "Section Break",
			"insert_after": "terms",
			"module": "Sallmeq ERP",
		},
		{
			"fieldname": "quote_template",
			"label": "Quote Template",
			"fieldtype": "Link",
			"options": "Quote Template",
			"insert_after": "quote_builder_section",
			"module": "Sallmeq ERP",
		},
		{
			"fieldname": "quote_intro_override",
			"label": "Quote Intro Override",
			"fieldtype": "Text Editor",
			"insert_after": "quote_template",
			"module": "Sallmeq ERP",
		},
		{
			"fieldname": "quote_terms_override",
			"label": "Quote Terms Override",
			"fieldtype": "Text Editor",
			"insert_after": "quote_intro_override",
			"module": "Sallmeq ERP",
		},
		{
			"fieldname": "quote_documents",
			"label": "Quote Documents",
			"fieldtype": "Table",
			"options": "Quote Template Document",
			"insert_after": "quote_terms_override",
			"module": "Sallmeq ERP",
		},
	],
	"Quotation Item": [
		{
			"fieldname": "make",
			"label": "Make",
			"fieldtype": "Data",
			"insert_after": "item_code",
			"in_list_view": 1,
			"columns": 2,
			"module": "Sallmeq ERP",
		},
		{
			"fieldname": "supply_rate",
			"label": "Supply Rate",
			"fieldtype": "Currency",
			"insert_after": "uom",
			"in_list_view": 1,
			"columns": 2,
			"module": "Sallmeq ERP",
		},
		{
			"fieldname": "installation_rate",
			"label": "Installation Rate",
			"fieldtype": "Currency",
			"insert_after": "supply_rate",
			"in_list_view": 1,
			"columns": 2,
			"read_only": 0,
			"module": "Sallmeq ERP",
		},
		{
			"fieldname": "generated_spec_description",
			"label": "Generated Spec Description",
			"fieldtype": "Small Text",
			"insert_after": "installation_rate",
			"hidden": 1,
			"read_only": 1,
			"module": "Sallmeq ERP",
		},
	]
}
