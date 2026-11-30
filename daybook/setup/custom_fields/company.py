"""Custom fields on Company (after "Parent Company").

- segment : Link -> Segment (Wind / Solar / Hybrid / Common Infra), shown on the form
- project : Link -> Project, hidden; used by reports to map Company -> Project
            (one project, e.g. "Buldhana 100 Mw", can span several companies, so the
            standard Project.company field alone is not enough)
- plant   : Link -> Plant, hidden; the company's plant (also its Profit Centre)
- site    : Link -> Sites, hidden; the company's site

Also seeds the default Segment records.
"""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

DEFAULT_SEGMENTS = ("Wind", "Solar", "Hybrid", "Common Infra")

CUSTOM_FIELDS = {
	"Company": [
		{
			"fieldname": "segment",
			"label": "Segment",
			"fieldtype": "Link",
			"options": "Segment",
			"insert_after": "parent_company",
			"in_standard_filter": 1,
			"module": "Daybook",
		},
		{
			"fieldname": "project",
			"label": "Project",
			"fieldtype": "Link",
			"options": "Project",
			"insert_after": "segment",
			"hidden": 1,
			"module": "Daybook",
		},
		{
			"fieldname": "plant",
			"label": "Plant",
			"fieldtype": "Link",
			"options": "Plant",
			"insert_after": "project",
			"hidden": 1,
			"module": "Daybook",
		},
		{
			"fieldname": "site",
			"label": "Site",
			"fieldtype": "Link",
			"options": "Sites",
			"insert_after": "plant",
			"hidden": 1,
			"module": "Daybook",
		},
	],
}


def setup():
	create_default_segments()
	create_custom_fields(CUSTOM_FIELDS, update=True)


def create_default_segments():
	for name in DEFAULT_SEGMENTS:
		if not frappe.db.exists("Segment", name):
			frappe.get_doc({"doctype": "Segment", "segment_name": name}).insert(ignore_permissions=True)
