# -*- coding: utf-8 -*-
from odoo import fields, models


class MailingContact(models.Model):
    _inherit = "mailing.contact"

    union_partner_id = fields.Many2one(
        "res.partner", string="Union Member", index="btree_not_null", ondelete="cascade",
        readonly=True,
        help="The member this list contact is kept in step with.")
