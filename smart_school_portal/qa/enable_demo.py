"""For the fictional Grade 7/8 demonstration only. No invitations, passwords or mail."""
from odoo import Command


def enable(root):
    if not root.cr.dbname.startswith("ss5_demo_"):
        raise RuntimeError("Use a separate ss5_demo_<suffix> database with the completed Grade 7/8 fixture.")
    app = root.ref("smart_school_core.aarav")
    contact = root.ref("smart_school_core.guardian_raj")
    if (app.state != "enrolled" or len(app.enrollment_id.student_id.enrollment_ids) != 2
            or contact.email != "raj.patel@example.invalid"):
        raise RuntimeError("Run the included operations grade_demo.py fixture first.")
    link = app.enrollment_id.student_id.guardian_ids.filtered(lambda x: x.partner_id == contact)
    link.write({"academic_access": True, "financial_access": True})
    users = root["res.users"]
    if not root["school.application"].search_count([
        ("applicant_name", "=", "Mira Patel"), ("guardian_partner_id", "=", contact.id)]):
        registrar = users.search([("login", "=", "ss5.demo.admin@example.invalid")], limit=1)
        principal = users.search([("login", "=", "ss5.demo.principal@example.invalid")], limit=1)
        second = root["school.application"].with_user(registrar).create({
            "applicant_name": "Mira Patel", "birth_date": "2012-04-20",
            "guardian_partner_id": contact.id, "billing_partner_id": contact.id,
            "target_section_id": root.ref("smart_school_core.section_next").id,
            "start_date": "2026-06-01", "requested_roll": 15})
        second.action_verify()
        second.with_user(principal).action_approve()
        second.action_confirm()
        second.enrollment_id.student_id.guardian_ids.sudo().write({"academic_access": True})
    account = users.search([("partner_id", "=", contact.id)], limit=1)
    if not account:
        account = users.with_context(no_reset_password=True, mail_create_nosubscribe=True).create({
            "name": contact.name, "partner_id": contact.id, "login": contact.email,
            "group_ids": [Command.set([root.ref("base.group_portal").id])],
        })
    if not account.has_group("base.group_portal"):
        raise RuntimeError("The fictional contact must be a portal user.")
    root.cr.commit()
    print("Demo grants prepared. Use a local test password set by the administrator.")


enable(env)
