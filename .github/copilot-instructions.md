# Sallmeq ERP: rules for Copilot

Frappe/ERPNext v16 in Docker (frappe_docker, pwd.yml + compose.custom.yml, site "frontend"). I cannot run bench.
This folder is the ONLY place you may edit. Never touch frappe or erpnext core.
Python package: ./sallmeq_customization/ (inner). Module name: "Sallmeq ERP" (folder sallmeq_erp).

## Folder and naming convention (by screen = DocType, snake_case)
sallmeq_customization/
  hooks.py                      one commented block per screen: "# --- Item ---"
  patches.txt                   [pre_model_sync] / [post_model_sync]
  customizations/<screen>/      ALL code for that screen
    <screen>.py                 doc_events handlers (validate, on_update ...)
    <screen>.js                 form script (registered via doctype_js)
    <feature>.py                feature logic, e.g. specifications_sync.py, excel_export.py
    custom_fields.py            CUSTOM_FIELDS = {"<DocType>": [...]} for that screen
    api.py                      @frappe.whitelist() methods, only if needed
  setup/install.py              after_migrate: merge all custom_fields.py and call create_custom_fields
  patches/<screen>/<verb>_<what>.py   e.g. patches/item/remove_type_from_specifications.py
  CUSTOMIZATIONS.md             registry: screen | what | files | hooks | patches

Examples: Item -> customizations/item/, Quotation -> customizations/quotation/,
Sales Order -> customizations/sales_order/. Create a new screen folder (with __init__.py) when needed.

## Rules
- Hooks: doc_events path = sallmeq_customization.customizations.<screen>.<screen>.<event>;
  doctype_js = {"<DocType>": "customizations/<screen>/<screen>.js"}.
- Custom fields go through custom_fields.py + setup/install.py, never manual edits. Set module = "Sallmeq ERP". Field names snake_case.
- Every patch is registered in patches.txt with its full dotted path and must be idempotent.
- After every change, update CUSTOMIZATIONS.md.
- Helpers shared by several screens go in sallmeq_customization/utils.py.
- Finish every task with the exact commands I must run:
  fbench --site frontend migrate
  fbench build --app sallmeq_customization
  fbench --site frontend clear-cache
  docker compose -f pwd.yml -f compose.custom.yml restart backend websocket queue-short queue-long scheduler frontend
- Explore first and wait for my "go" before writing code. Ask before any change that could alter or delete existing data.