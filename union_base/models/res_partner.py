# -*- coding: utf-8 -*-
from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ResPartner(models.Model):
    _inherit = "res.partner"

    union_facility_id = fields.Many2one(
        "union.facility", string="Facility", index=True,
        help="Where this member works. If the facility has only one "
             "bargaining unit, it's filled in for you.")
    bargaining_unit_id = fields.Many2one(
        "union.unit", string="Bargaining Unit", index=True,
        domain="[('facility_id', '=', union_facility_id)] if union_facility_id else []",
        help="The unit this person belongs to under their contract's "
             "recognition clause.")
    union_contract_id = fields.Many2one(
        related="bargaining_unit_id.contract_id", string="Contract")
    job_classification = fields.Char(
        help="The person's actual job title or classification. Free text, "
             "since employers add and rename titles over time.")
    shift = fields.Selection(
        [("day", "Day"), ("evening", "Evening"), ("night", "Night")])
    contract_shift_notes = fields.Text(
        related="bargaining_unit_id.contract_id.shift_notes",
        string="Shifts and Differentials")
    hire_date = fields.Date(help="Used for seniority.")
    is_steward = fields.Boolean(string="Is a Union Steward")
    steward_unit_ids = fields.Many2many(
        "union.unit", string="Units Represented as Steward",
        help="Which bargaining unit(s) this person is designated to "
             "represent as steward. Defaults to their own unit.")
    steward_designated_date = fields.Date(
        help="When the employer was told, in writing, that this person is a "
             "steward. Most contracts require that notice.")

    # ---- HR and management: contacts only, never users ----
    employer_role = fields.Selection(
        [("hr", "HR"), ("management", "Management")],
        string="Employer Contact", index=True,
        help="Someone from the employer's HR or management. They can be "
             "emailed from grievances and meetings, but never get a login, "
             "portal access or follow anything here.")
    employer_facility_ids = fields.Many2many(
        "union.facility", "union_facility_employer_contact_rel", "partner_id", "facility_id",
        string="Facilities Covered")
    employer_reports_to_id = fields.Many2one(
        "res.partner", string="Reports To", index=True,
        domain="[('employer_role', '!=', False), ('id', '!=', id)]")
    employer_report_ids = fields.One2many(
        "res.partner", "employer_reports_to_id", string="Direct Reports")
    employer_chain = fields.Char(
        string="Chain of Command", compute="_compute_employer_chain",
        help="Who this person reports to, up the line.")

    @api.depends("employer_reports_to_id", "employer_reports_to_id.employer_reports_to_id",
                 "employer_reports_to_id.function", "employer_reports_to_id.name")
    def _compute_employer_chain(self):
        for partner in self:
            names, boss, seen = [], partner.employer_reports_to_id, set()
            while boss and boss.id not in seen and len(names) < 10:
                seen.add(boss.id)
                names.append(f"{boss.name} ({boss.function})" if boss.function else boss.name)
                boss = boss.employer_reports_to_id
            partner.employer_chain = " › ".join(names)

    @api.constrains("employer_reports_to_id")
    def _check_employer_reports_to(self):
        if self._has_cycle("employer_reports_to_id"):
            raise ValidationError(self.env._(
                "Someone can't report to themselves, directly or up the line."))

    @api.constrains("employer_role", "bargaining_unit_id", "is_steward")
    def _check_employer_role_not_member(self):
        for partner in self.filtered("employer_role"):
            if partner.bargaining_unit_id or partner.is_steward:
                raise ValidationError(self.env._(
                    "%s is marked as employer HR or management, so they can't "
                    "also be a member or steward.", partner.name))

    @api.constrains("employer_role")
    def _check_employer_role_no_user(self):
        for partner in self.filtered("employer_role"):
            if partner.with_context(active_test=False).user_ids:
                raise ValidationError(self.env._(
                    "%s has a login, so they can't be marked as employer HR or "
                    "management. Employer contacts never get access.", partner.name))

    # ---- facility and unit kept in step ----

    @api.onchange("union_facility_id")
    def _onchange_union_facility_id(self):
        for partner in self:
            facility = partner.union_facility_id
            if partner.bargaining_unit_id.facility_id != facility:
                partner.bargaining_unit_id = facility.unit_ids if len(facility.unit_ids) == 1 else False

    @api.onchange("bargaining_unit_id")
    def _onchange_bargaining_unit_id(self):
        for partner in self:
            if partner.bargaining_unit_id.facility_id:
                partner.union_facility_id = partner.bargaining_unit_id.facility_id

    @api.model
    def _union_fill_facility_unit(self, vals, current=None):
        """Imports and code get the same help as the form: a unit sets its
        facility, and a facility with only one unit sets the unit. Moving
        someone to another facility drops a unit that belongs to the old one."""
        if vals.get("bargaining_unit_id"):
            unit = self.env["union.unit"].browse(vals["bargaining_unit_id"])
            if unit.facility_id and "union_facility_id" not in vals:
                vals["union_facility_id"] = unit.facility_id.id
        elif vals.get("union_facility_id") and "bargaining_unit_id" not in vals:
            facility = self.env["union.facility"].browse(vals["union_facility_id"])
            if current is not None and all(
                    p.bargaining_unit_id.facility_id == facility for p in current
                    if p.bargaining_unit_id):
                if all(p.bargaining_unit_id for p in current):
                    return vals
            if len(facility.unit_ids) == 1:
                vals["bargaining_unit_id"] = facility.unit_ids.id
            elif current is not None:
                vals["bargaining_unit_id"] = False
        return vals

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._union_fill_facility_unit(vals)
        return super().create(vals_list)

    def write(self, vals):
        if "bargaining_unit_id" in vals or "union_facility_id" in vals:
            vals = self._union_fill_facility_unit(dict(vals), current=self)
        return super().write(vals)

    @api.onchange("is_steward")
    def _onchange_is_steward_default_unit(self):
        for partner in self:
            if partner.is_steward and partner.bargaining_unit_id \
                    and partner.bargaining_unit_id not in partner.steward_unit_ids:
                partner.steward_unit_ids = [(4, partner.bargaining_unit_id.id)]

    def action_mark_dues_current(self):
        """Create/refresh one year of a 'paid' membership line without
        going through membership's invoice-driven renewal workflow. Dues
        are usually deducted by the employer's payroll (check-off), not
        invoiced through this database, so there's never an invoice to
        drive membership_state's own compute off of.
        """
        today = fields.Date.context_today(self)
        dues_product = self.env.ref(
            "union_base.product_template_union_dues").product_variant_id
        for partner in self:
            line = partner.member_line_ids.filtered(
                lambda line: not line.date_to or line.date_to >= today)[:1]
            values = {
                "partner_id": partner.id,
                "membership_id": dues_product.id,
                "member_price": dues_product.list_price,
                "date_from": today,
                "date_to": today + relativedelta(years=1),
                "state": "paid",
            }
            if line:
                line.write(values)
            else:
                self.env["membership.membership_line"].create(values)
