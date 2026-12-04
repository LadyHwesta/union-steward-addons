# -*- coding: utf-8 -*-
from odoo import api, fields, models


class UnionEmployerContactsMixin(models.AbstractModel):
    """The facility a case is at and the employer's people on it. New cases
    take the member's facility and that facility's assigned HR rep. Listing
    someone here never makes them a follower: it's who to write to, and who
    is who."""
    _name = "union.employer.contacts.mixin"
    _description = "Facility and Employer Contacts on a Case"
    _union_member_field = "partner_id"

    facility_id = fields.Many2one(
        "union.facility", string="Facility", index=True,
        help="Filled in from the member; picks the HR rep below.")
    employer_contact_ids = fields.Many2many(
        "res.partner", string="HR and Management",
        domain=[("employer_role", "!=", False)],
        help="The employer's people on this. Never followers: to email one, "
             "add them to \"To\" on the message.")

    @api.onchange("facility_id")
    def _onchange_facility_id_hr_rep(self):
        for record in self:
            rep = record.facility_id.hr_rep_id
            if rep and rep not in record.employer_contact_ids:
                record.employer_contact_ids = [(4, rep.id)]

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            member_id = vals.get(self._union_member_field)
            if not vals.get("facility_id") and member_id:
                vals["facility_id"] = self.env["res.partner"].browse(member_id).union_facility_id.id
            if vals.get("facility_id") and "employer_contact_ids" not in vals:
                rep = self.env["union.facility"].browse(vals["facility_id"]).hr_rep_id
                if rep:
                    vals["employer_contact_ids"] = [(6, 0, rep.ids)]
        return super().create(vals_list)
