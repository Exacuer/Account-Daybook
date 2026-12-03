"""Approval workflow for Bank Guarantee Action.

Draft -> (Accounts User: Send for Approval) -> Pending Approval
Pending Approval -> (Bank Guarantee Approver: Approve) -> Approved (submitted, applied to the BG)
Pending Approval -> (Bank Guarantee Approver: Reject) -> Rejected -> (Accounts User: Revise) -> Draft
Approved -> (Bank Guarantee Approver: Cancel) -> Cancelled (restores the BG)

Created once; later edits made in the Workflow form are kept.
"""

import frappe

DOCTYPE = "Bank Guarantee Action"
WORKFLOW_NAME = "Bank Guarantee Action Approval"
MAKER = "Accounts User"
APPROVER = "Bank Guarantee Approver"

# state, doc_status, role allowed to edit, indicator style
STATES = (
	("Draft", "0", MAKER, ""),
	("Pending Approval", "0", APPROVER, "Warning"),
	("Approved", "1", APPROVER, "Success"),
	("Rejected", "0", MAKER, "Danger"),
	("Cancelled", "2", APPROVER, "Inverse"),
)

# state, action, next state, allowed role
TRANSITIONS = (
	("Draft", "Send for Approval", "Pending Approval", MAKER),
	("Pending Approval", "Approve", "Approved", APPROVER),
	("Pending Approval", "Reject", "Rejected", APPROVER),
	("Rejected", "Revise", "Draft", MAKER),
	("Approved", "Cancel", "Cancelled", APPROVER),
)


def setup():
	if not frappe.db.exists("Role", APPROVER):
		frappe.get_doc({"doctype": "Role", "role_name": APPROVER, "desk_access": 1}).insert(
			ignore_permissions=True
		)
	for state, _doc_status, _role, style in STATES:
		if not frappe.db.exists("Workflow State", state):
			frappe.get_doc(
				{"doctype": "Workflow State", "workflow_state_name": state, "style": style}
			).insert(ignore_permissions=True)
	for _state, action, _next_state, _role in TRANSITIONS:
		if not frappe.db.exists("Workflow Action Master", action):
			frappe.get_doc({"doctype": "Workflow Action Master", "workflow_action_name": action}).insert(
				ignore_permissions=True
			)
	if not frappe.db.exists("Workflow", WORKFLOW_NAME):
		create_workflow()


def create_workflow():
	frappe.get_doc(
		{
			"doctype": "Workflow",
			"workflow_name": WORKFLOW_NAME,
			"document_type": DOCTYPE,
			"workflow_state_field": "workflow_state",
			"is_active": 1,
			"send_email_alert": 1,
			"states": [
				{"state": state, "doc_status": doc_status, "allow_edit": role}
				for state, doc_status, role, _style in STATES
			],
			"transitions": [
				{
					"state": state,
					"action": action,
					"next_state": next_state,
					"allowed": role,
					"allow_self_approval": 1,
				}
				for state, action, next_state, role in TRANSITIONS
			],
		}
	).insert(ignore_permissions=True)
