# -*- coding: utf-8 -*-
from odoo import fields, models

REASONS = [
    ("self", "It's their own request"),
    ("related", "Related to the member"),
    ("close", "Close personal relationship"),
    ("facility", "Works at the same facility"),
    ("other", "Another conflict"),
]


class UnionHardshipRecusal(models.Model):
    """Someone kept out of a request: no vote, and no sight of the
    discussion (see the record rules)."""
    _name = "union.hardship_recusal"
    _description = "Hardship Request Recusal"
    _order = "id"

    request_id = fields.Many2one(
        "union.hardship_request", required=True, ondelete="cascade", index=True)
    user_id = fields.Many2one("res.users", string="Recused", required=True)
    reason = fields.Selection(REASONS, required=True)
    note = fields.Char()

    _one_recusal = models.Constraint(
        "UNIQUE(request_id, user_id)", "They're already recused.")
