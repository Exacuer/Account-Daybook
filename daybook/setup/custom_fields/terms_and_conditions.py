"""Custom fields on Terms and Conditions (ERPNext), so each record can be one Annexure-A clause.

- clause_heading   (below Title): which Annexure-A heading this template is for.
- annexure_default (below Clause Heading): added by "Get Default Clauses" on the PO's
  Annexure-A table.

See daybook.buying.purchase_order.annexure.
"""

from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from daybook.buying.purchase_order.annexure import ANNEXURE_HEADINGS

CUSTOM_FIELDS = {
	"Terms and Conditions": [
		{
			"fieldname": "clause_heading",
			"label": "Clause Heading (PO Annexure-A)",
			"fieldtype": "Select",
			"options": "\n" + "\n".join(ANNEXURE_HEADINGS),
			"insert_after": "title",
			"in_list_view": 1,
			"in_standard_filter": 1,
			"description": "Set this to use the template as a clause in the Purchase Order's Annexure-A table.",
			"module": "Daybook",
		},
		{
			"fieldname": "annexure_default",
			"label": "Include by Default in PO Annexure",
			"fieldtype": "Check",
			"insert_after": "clause_heading",
			"depends_on": "eval:doc.clause_heading",
			"description": "Added to a Purchase Order by the Annexure-A table's Get Default Clauses button.",
			"module": "Daybook",
		},
	],
}


def setup():
	create_custom_fields(CUSTOM_FIELDS, update=True)
