from odoo import api, fields, models

from .family import Family


class PortalEntry(models.Model):
    _inherit = "portal.entry"

    def _filter_visible_portal_cards(self):
        cards = super()._filter_visible_portal_cards()
        school = self.env.ref("smart_school_portal.my_school_entry", raise_if_not_found=False)
        if not school or school not in self:
            return cards
        return (cards | school) if Family(self.env).links else (cards - school)


class Move(models.Model):
    _inherit = "account.move"

    # A stored marker avoids evaluating guardian dates inside a cached access rule.
    # External invoices keep their existing account module permissions.
    school_fee_document = fields.Boolean(
        compute="_compute_school_fee_document", store=True, compute_sudo=True, copy=False,
    )

    @api.depends("school_run_ids", "reversed_entry_id.school_run_ids")
    def _compute_school_fee_document(self):
        for m in self:
            m.school_fee_document = bool(m.school_run_ids or m.reversed_entry_id.school_run_ids)

