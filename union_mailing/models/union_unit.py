# -*- coding: utf-8 -*-
from odoo import api, fields, models


class UnionUnit(models.Model):
    _inherit = "union.unit"

    mailing_list_id = fields.Many2one(
        "mailing.list", string="Mailing List", ondelete="set null", copy=False,
        help="Everyone in this unit with an email address, kept up to date.")

    def _union_mailing_list_name(self):
        self.ensure_one()
        return self.display_name

    def _union_create_mailing_lists(self):
        for unit in self.filtered(lambda u: not u.mailing_list_id):
            unit.mailing_list_id = self.env["mailing.list"].sudo().create({
                "name": unit._union_mailing_list_name(), "is_public": False})

    def _union_rename_mailing_lists(self):
        for unit in self.filtered("mailing_list_id"):
            name = unit._union_mailing_list_name()
            if unit.mailing_list_id.name != name:
                unit.mailing_list_id.sudo().name = name

    @api.model_create_multi
    def create(self, vals_list):
        units = super().create(vals_list)
        units._union_create_mailing_lists()
        return units

    def write(self, vals):
        result = super().write(vals)
        if {"name", "facility_id"} & set(vals):
            self._union_rename_mailing_lists()
        return result


class UnionFacility(models.Model):
    _inherit = "union.facility"

    def write(self, vals):
        result = super().write(vals)
        if "name" in vals:
            self.unit_ids._union_rename_mailing_lists()
        return result
