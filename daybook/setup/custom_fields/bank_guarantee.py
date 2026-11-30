"""Custom fields on Bank Guarantee (ERPNext) for BGs created from a Purchase Order.

- claim_expiry_date (after End Date), attachment and remarks (after More Information).

On submit the BG is copied into the PO's "Bank Guarantee" tab
(daybook.buying.purchase_order.bank_guarantee).
"""

from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

CUSTOM_FIELDS = {
	"Bank Guarantee": [
		{
			"fieldname": "claim_expiry_date",
			"label": "Claim Expiry Date",
			"fieldtype": "Date",
			"insert_after": "end_date",
			"module": "Daybook",
		},
		{
			"fieldname": "attachment",
			"label": "Attachment",
			"fieldtype": "Attach",
			"insert_after": "more_information",
			"module": "Daybook",
		},
		{
			"fieldname": "remarks",
			"label": "Remarks",
			"fieldtype": "Small Text",
			"insert_after": "attachment",
			"module": "Daybook",
		},
	],
}


def setup():
	create_custom_fields(CUSTOM_FIELDS, update=True)
