# -*- coding: utf-8 -*-
from odoo import api, fields, models


class UnionFacility(models.Model):
    """A workplace: a hospital, a clinic, a site. Each has one or more
    bargaining units, each unit with its own contract (a hospital where the
    nurses and everyone else bargain separately has two units)."""
    _name = "union.facility"
    _description = "Facility"
    _order = "name"

    name = fields.Char(required=True)
    code = fields.Char(help="Short name used on forms and lists.")
    employer_id = fields.Many2one(
        "res.partner", string="Employer", domain=[("is_company", "=", True)],
        help="Who runs the facility, e.g. the health system that owns the hospital.")
    street = fields.Char()
    city = fields.Char()
    unit_ids = fields.One2many("union.unit", "facility_id", string="Bargaining Units")
    member_ids = fields.One2many("res.partner", "union_facility_id", string="Members")
    member_count = fields.Integer(compute="_compute_member_count")
    hr_rep_id = fields.Many2one(
        "res.partner", string="Assigned HR Rep",
        domain=[("employer_role", "!=", False)],
        help="The HR person everything at this facility goes through first. "
             "Filled in on new grievances here.")
    employer_contact_ids = fields.Many2many(
        "res.partner", "union_facility_employer_contact_rel", "facility_id", "partner_id",
        string="HR and Management", domain=[("employer_role", "!=", False)])
    notes = fields.Html()
    active = fields.Boolean(default=True)

    @api.depends("member_ids")
    def _compute_member_count(self):
        for facility in self:
            facility.member_count = len(facility.member_ids)
