# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import ValidationError

from odoo.addons.base.models.res_partner import _tz_get

from .union_hardship_plan import MONTHS


class UnionHardshipFund(models.Model):
    _inherit = "union.hardship_fund"

    contributions_open = fields.Boolean(
        string="Take Contributions Online", tracking=True,
        help="Until this is on, only fund managers can open the page, and no "
             "recurring contribution is charged. A charity usually has to be "
             "registered with its state before it asks for money.")
    contribution_account_id = fields.Many2one(
        "account.account", string="Contributions Account", tracking=True,
        domain="[('company_ids', 'in', company_id), "
               "('account_type', 'in', ('income', 'income_other'))]",
        help="The income account contributions are booked to.")
    timezone = fields.Selection(
        _tz_get, string="Time Zone", tracking=True,
        default=lambda self: self.env.company.partner_id.tz or self.env.user.tz,
        help="Decides the date on receipts, which matters on December 31.")
    contribution_amounts = fields.Char(
        string="Suggested Amounts", default="10, 25, 50, 100", required=True)
    contribution_min = fields.Monetary(
        string="Smallest Contribution", default=5.0, required=True,
        help="Very small payments cost more in card fees than they bring in, "
             "and attract people testing stolen cards.")
    gifts_deductible = fields.Boolean(
        string="Contributions Are Tax-Deductible", tracking=True,
        help="Turn this on only once the IRS has recognized the organization "
             "as a 501(c)(3). It changes what the page and receipts say.")
    contribution_title = fields.Char(
        string="Page Title", translate=True, required=True,
        default=lambda self: self.env._("Give to the Hardship Fund"))
    contribution_intro = fields.Html(
        string="Introduction", translate=True,
        default=lambda self: self.env._(
            "<p>Help a coworker through a hard time. Every contribution goes to "
            "the fund, and a committee decides each request privately.</p>"))
    contribution_note = fields.Html(
        string="Small Print", translate=True,
        default=lambda self: self.env._(
            "<p>Your name and contribution are seen only by the people who manage "
            "the fund. Your employer isn't told, and nothing comes out of your "
            "paycheck.</p>"))
    contribution_thanks = fields.Html(
        string="Thank-You Text", translate=True,
        default=lambda self: self.env._(
            "<p>Your contribution will help someone through a hard time.</p>"),
        help="Shown after giving, and in the receipt.")
    contribution_url = fields.Char(
        string="Page Address", compute="_compute_contribution_url")
    recurring_total = fields.Monetary(
        string="Recurring per Month", compute="_compute_recurring_total",
        help="Quarterly and annual contributions are spread over their months.",
        groups="union_hardship_fund.group_hardship_manager")

    @api.constrains("contributions_open", "contribution_account_id", "company_id", "timezone")
    def _check_contributions(self):
        for fund in self.sudo():
            account = fund.contribution_account_id
            if account and fund.company_id not in account.company_ids:
                raise ValidationError(self.env._(
                    "The contributions account has to belong to %s, the company "
                    "that keeps this fund's books.", fund.company_id.name))
            if fund.contributions_open and not account:
                raise ValidationError(self.env._(
                    "Choose the contributions account before taking "
                    "contributions online."))
            if fund.contributions_open and not fund.timezone:
                raise ValidationError(self.env._(
                    "Choose the fund's time zone before taking contributions "
                    "online. It decides the date on receipts."))

    @api.constrains("contribution_amounts", "contribution_min")
    def _check_contribution_amounts(self):
        for fund in self:
            if fund.contribution_min <= 0:
                raise ValidationError(self.env._(
                    "The smallest contribution has to be more than zero."))
            try:
                fund._amounts()
            except ValueError as error:
                raise ValidationError(self.env._(
                    "Suggested amounts are numbers with commas between them, "
                    "such as 10, 25, 50.")) from error

    @api.onchange("company_id")
    def _onchange_company_id(self):
        super()._onchange_company_id()
        self.contribution_account_id = False

    def _compute_contribution_url(self):
        for fund in self:
            fund.contribution_url = f"{fund.get_base_url()}/hardship-fund/contribute"

    def _compute_recurring_total(self):
        totals = dict.fromkeys(self.ids, 0.0)
        for fund, frequency, amount in self.env["union.hardship_plan"]._read_group(
                [("fund_id", "in", self.ids), ("state", "=", "active")],
                ["fund_id", "frequency"], ["amount:sum"]):
            totals[fund.id] += amount / MONTHS[frequency]
        for fund in self:
            fund.recurring_total = totals.get(fund.id, 0.0)

    def _amounts(self):
        self.ensure_one()
        amounts = [float(a) for a in self.contribution_amounts.split(",") if a.strip()]
        return [a for a in amounts if a >= self.contribution_min]

    def _payment_prefix(self):
        return "HARDSHIP"

    def _contribution_journal(self):
        self.ensure_one()
        journal = self.journal_id or self.env["account.journal"].search([
            ("type", "=", "general"), ("company_id", "=", self.company_id.id)], limit=1)
        if not journal:
            raise ValidationError(self.env._(
                "No miscellaneous-operations journal found for %s.",
                self.company_id.name))
        return journal
