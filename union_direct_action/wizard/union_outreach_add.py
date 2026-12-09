# -*- coding: utf-8 -*-
from odoo import _, api, fields, models


class UnionOutreachAdd(models.TransientModel):
    """Put contacts on a direct action's outreach list. Opened from the
    action, or from a selection in Contacts (Actions > Add to Outreach
    List). Contacts already on the list are skipped."""

    _name = "union.outreach.add"
    _description = "Add Contacts to an Outreach List"

    action_id = fields.Many2one("union.direct_action", string="Direct Action", required=True)
    partner_ids = fields.Many2many("res.partner", string="Contacts")
    split = fields.Boolean(
        string="Split between the team now", default=True,
        help="Deal the new contacts out to the action's outreach team.")

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        ctx = self.env.context
        if ctx.get("active_model") == "res.partner" and ctx.get("active_ids") \
                and "partner_ids" in fields_list:
            res["partner_ids"] = [(6, 0, ctx["active_ids"])]
        return res

    def action_add(self):
        self.ensure_one()
        existing = self.action_id.outreach_ids.partner_id
        new = self.partner_ids - existing
        self.env["union.outreach"].create([
            {"action_id": self.action_id.id, "partner_id": partner.id} for partner in new])
        if self.split and self.action_id.team_user_ids:
            self.action_id.action_split_outreach()
        skipped = len(self.partner_ids) - len(new)
        message = _("%(added)s contact(s) added.", added=len(new))
        if skipped:
            message += " " + _("%(skipped)s already on the list.", skipped=skipped)
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "message": message,
                "type": "success",
                "sticky": False,
                "next": self.action_id.action_open_outreach(),
            },
        }
