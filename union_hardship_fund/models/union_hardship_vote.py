# -*- coding: utf-8 -*-
from odoo import fields, models


class UnionHardshipVote(models.Model):
    _name = "union.hardship_vote"
    _description = "Hardship Request Vote"
    _order = "id"

    request_id = fields.Many2one(
        "union.hardship_request", required=True, ondelete="cascade", index=True)
    user_id = fields.Many2one("res.users", string="Voted By", required=True)
    decision = fields.Selection(
        [("approve", "Approve"), ("deny", "Deny")], required=True)
    amount = fields.Monetary(string="Amount Voted On")
    currency_id = fields.Many2one(related="request_id.currency_id")
    no_conflict = fields.Boolean(
        string="Confirmed No Conflict",
        help="Confirmed they aren't related to the member and have nothing to "
             "gain from the decision.")
    comment = fields.Text()

    _one_vote = models.Constraint(
        "UNIQUE(request_id, user_id)", "Each person has one vote per request.")
