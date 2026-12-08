from __future__ import annotations


CHILD_DOCTYPE = "Item Specification Row"

CUSTOM_FIELDS = {
	"Item": [
		{
			"fieldname": "specifications_tab",
			"label": "Specifications",
			"fieldtype": "Tab Break",
			"insert_after": "description",
			"module": "Sallmeq ERP",
		},
		{
			"fieldname": "specifications_section",
			"label": "Specifications",
			"fieldtype": "Section Break",
			"insert_after": "specifications_tab",
			"depends_on": "",
			"module": "Sallmeq ERP",
		},
		{
			"fieldname": "specifications",
			"label": "Specifications",
			"fieldtype": "Table",
			"options": CHILD_DOCTYPE,
			"insert_after": "specifications_section",
			"depends_on": "",
			"module": "Sallmeq ERP",
		},
	]
}
