# -*- coding: utf-8 -*-
from odoo import api, fields, models


class UnionUnit(models.Model):
    _name = "union.unit"
    _description = "Bargaining Unit"
    _order = "facility_id, name"

    name = fields.Char(required=True)
    code = fields.Char(help="Short code, e.g. the unit abbreviation used on "
                            "grievance forms.")
    description = fields.Text()
    facility_id = fields.Many2one(
        "union.facility", string="Facility", ondelete="restrict", index=True,
        help="Where this unit works. A facility can have more than one unit, "
             "each with its own contract.")
    contract_id = fields.Many2one(
        "union.contract", string="Contract", ondelete="restrict",
        help="The collective bargaining agreement covering this unit.")
    member_ids = fields.One2many(
        "res.partner", "bargaining_unit_id", string="Members")
    member_count = fields.Integer(compute="_compute_member_count")

    @api.depends("member_ids")
    def _compute_member_count(self):
        for unit in self:
            unit.member_count = len(unit.member_ids)

    @api.depends("name", "facility_id.name")
    def _compute_display_name(self):
        for unit in self:
            unit.display_name = (f"{unit.facility_id.name}: {unit.name}"
                                 if unit.facility_id else unit.name)
