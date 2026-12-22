# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError

from ..models.union_hardship_recusal import REASONS


class UnionHardshipVoteWizard(models.TransientModel):
    _name = "union.hardship_vote_wizard"
    _description = "Vote on a Hardship Request"

    request_id = fields.Many2one("union.hardship_request", required=True, readonly=True)
    currency_id = fields.Many2one(related="request_id.currency_id")
    amount = fields.Monetary(related="request_id.amount_approved", string="Amount")
    decision = fields.Selection(
        [("approve", "Approve"), ("deny", "Deny")], required=True)
    comment = fields.Text(help="Seen by committee members who aren't recused.")
    no_conflict = fields.Boolean(
        string="I'm not related to this member and have no conflict of interest")

    def action_vote(self):
        self.ensure_one()
        self.request_id._register_vote(self.decision, self.comment, self.no_conflict)
        return {"type": "ir.actions.act_window_close"}


class UnionHardshipRecuseWizard(models.TransientModel):
    _name = "union.hardship_recuse_wizard"
    _description = "Recuse from a Hardship Request"

    request_id = fields.Many2one("union.hardship_request", required=True, readonly=True)
    user_id = fields.Many2one(
        "res.users", string="Who", required=True,
        domain="[('id', 'in', allowed_user_ids)]")
    allowed_user_ids = fields.Many2many("res.users", compute="_compute_allowed_user_ids")
    reason = fields.Selection(
        [r for r in REASONS if r[0] != "self"], required=True, default="related")
    note = fields.Char()

    @api.depends("request_id")
    def _compute_allowed_user_ids(self):
        manager = self.env.user.has_group("union_hardship_fund.group_hardship_manager")
        for wizard in self:
            seats = wizard.request_id.fund_id._current_seats()
            wizard.allowed_user_ids = (
                seats.user_id if manager else seats.user_id & self.env.user)

    def action_recuse(self):
        self.ensure_one()
        request = self.request_id
        request.check_access("write")
        if self.user_id not in self.allowed_user_ids:
            raise AccessError(self.env._("You can only recuse yourself."))
        if request.state not in ("submitted", "under_review"):
            raise UserError(self.env._("This request has already been decided."))
        request.sudo()._recuse(self.user_id, self.reason, self.note)
        if self.user_id != self.env.user:
            return {"type": "ir.actions.act_window_close"}
        # They can't open it any more: back to the list.
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "union_hardship_fund.union_hardship_request_action")
        return {**action, "target": "main"}
