# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


class UnionHardshipCommitteeMember(models.Model):
    """A seat on a fund's committee. It gives access to that fund's requests
    only: never to grievances, Weingarten meetings or direct actions."""
    _name = "union.hardship_committee_member"
    _description = "Hardship Fund Committee Member"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _rec_name = "partner_id"
    _order = "fund_id, role, id"

    fund_id = fields.Many2one(
        "union.hardship_fund", required=True, ondelete="restrict",
        default=lambda self: self.env["union.hardship_fund"].search([], limit=1))
    partner_id = fields.Many2one(
        "res.partner", string="Name", required=True, tracking=True,
        ondelete="restrict", domain="[('is_company', '=', False)]")
    email = fields.Char(related="partner_id.email", readonly=False)
    facility_id = fields.Many2one(
        "union.facility", related="partner_id.union_facility_id",
        string="Facility", readonly=False)
    user_id = fields.Many2one(
        "res.users", string="Login", compute="_compute_user_id",
        compute_sudo=True)
    can_open_requests = fields.Boolean(
        string="Can Open Requests", compute="_compute_user_id", compute_sudo=True)
    role = fields.Selection(
        [("chair", "Chair"), ("reviewer", "Reviewer"),
         ("secretary", "Secretary"), ("treasurer", "Treasurer")],
        default="reviewer", required=True, tracking=True)
    can_vote = fields.Boolean(
        compute="_compute_can_vote", store=True, readonly=False, tracking=True)
    date_start = fields.Date(
        string="Term Starts", default=fields.Date.context_today, tracking=True)
    date_end = fields.Date(
        string="Term Ends", tracking=True,
        help="Access ends by itself the day after.")
    agreement_date = fields.Date(
        string="Agreement Signed", tracking=True,
        help="When they signed the confidentiality and conflict of interest "
             "agreement. Attach the signed copy below.")
    is_current = fields.Boolean(
        string="Active Now", compute="_compute_is_current", compute_sudo=True)
    login_created = fields.Boolean(readonly=True, copy=False)
    active = fields.Boolean(default=True, tracking=True)
    note = fields.Text()

    _one_seat = models.UniqueIndex(
        "(fund_id, partner_id) WHERE active",
        "This person is already on the committee.")

    @api.depends("partner_id.user_ids.active", "partner_id.user_ids.group_ids")
    def _compute_user_id(self):
        group = self.env.ref("union_hardship_fund.group_hardship_committee")
        for seat in self:
            seat.user_id = seat.partner_id.user_ids.filtered(
                lambda u: u.active and not u.share)[:1]
            seat.can_open_requests = bool(seat.user_id) and group in seat.user_id.all_group_ids

    @api.depends("role")
    def _compute_can_vote(self):
        for seat in self:
            seat.can_vote = seat.role != "treasurer"

    @api.depends("active", "date_start", "date_end", "agreement_date",
                 "fund_id.require_agreement")
    @api.depends_context("uid", "tz")
    def _compute_is_current(self):
        today = fields.Date.context_today(self)
        for seat in self:
            seat.is_current = (
                seat.active
                and (not seat.date_start or seat.date_start <= today)
                and (not seat.date_end or seat.date_end >= today)
                and (seat.agreement_date or not seat.fund_id.require_agreement))

    @api.constrains("date_start", "date_end")
    def _check_term(self):
        for seat in self:
            if seat.date_start and seat.date_end and seat.date_end < seat.date_start:
                raise ValidationError(self.env._("The term ends before it starts."))

    def write(self, vals):
        result = super().write(vals)
        if vals.get("active") is False:
            self._remove_access()
        return result

    def unlink(self):
        self._remove_access(leaving=self)
        return super().unlink()

    def action_give_access(self):
        """Give the member's own login the committee right, making the login
        first if they have none. It's tied to the contact already here, so
        there's never a second contact to merge."""
        if not self.env.user.has_group("base.group_erp_manager"):
            raise AccessError(self.env._(
                "Only an administrator can create logins. Ask them to open "
                "this page and click Give Access."))
        group = self.env.ref("union_hardship_fund.group_hardship_committee")
        for seat in self:
            if seat.fund_id.require_agreement and not seat.agreement_date:
                raise UserError(self.env._(
                    "Enter the date %s signed the agreement first.",
                    seat.partner_id.name))
            user = seat.partner_id.with_context(active_test=False).user_ids.filtered(
                lambda u: not u.share)[:1]
            if user:
                user.write({"active": True, "group_ids": [(4, group.id)]})
            else:
                if not seat.partner_id.email:
                    raise UserError(self.env._(
                        "%s needs an email address: the invitation goes to it.",
                        seat.partner_id.name))
                self.env["res.users"].create({
                    "name": seat.partner_id.name,
                    "login": seat.partner_id.email,
                    "partner_id": seat.partner_id.id,
                    "group_ids": [(6, 0, [self.env.ref("base.group_user").id, group.id])],
                })
                seat.sudo().login_created = True
            seat.message_post(body=self.env._("Given access to the fund's requests."))
            self.env["union.hardship_request"].sudo().search([
                ("fund_id", "=", seat.fund_id.id),
                ("state", "=", "under_review")])._ask_for_votes()

    def _remove_access(self, leaving=None):
        """When someone leaves: take the committee right away, and archive the
        login if it was only made for the committee."""
        group = self.env.ref("union_hardship_fund.group_hardship_committee")
        manager = self.env.ref("union_hardship_fund.group_hardship_manager")
        steward = self.env.ref("union_base.group_union_steward")
        for seat in self.sudo():
            user = seat.user_id
            others = self.sudo().search([("partner_id", "=", seat.partner_id.id)]) - (leaving or seat)
            if not user or others or manager in user.all_group_ids:
                continue
            values = {"group_ids": [(3, group.id)]}
            if seat.login_created and steward not in user.all_group_ids:
                values["active"] = False
            user.write(values)

    @api.model
    def _cron_end_terms(self):
        self.search([("date_end", "<", fields.Date.context_today(self))]).write(
            {"active": False})
