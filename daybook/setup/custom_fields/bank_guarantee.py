"""Custom fields on Bank Guarantee (ERPNext) for BGs created from a Purchase Order.

- claim_expiry_date (after End Date), attachment and remarks (after More Information).
- bg_status and balance_amount: changed only by an approved Bank Guarantee Action.

On submit the BG is copied into the PO's "Bank Guarantee" tab
(daybook.buying.purchase_order.bank_guarantee).
"""

from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

BG_STATUSES = ("Active", "Extended", "Partially Returned", "Partially Returned & Extended", "Returned")

CUSTOM_FIELDS = {
	"Bank Guarantee": [
		{
			"fieldname": "bg_status",
			"label": "BG Status",
			"fieldtype": "Select",
			"options": "\n".join(BG_STATUSES),
			"default": "Active",
			"insert_after": "bg_type",
			"read_only": 1,
			"allow_on_submit": 1,
			"no_copy": 1,
			"in_list_view": 1,
			"in_standard_filter": 1,
			"module": "Daybook",
		},
		{
			"fieldname": "balance_amount",
			"label": "Balance Amount",
			"fieldtype": "Currency",
			"insert_after": "amount",
			"read_only": 1,
			"allow_on_submit": 1,
			"no_copy": 1,
			"module": "Daybook",
		},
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
