# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import ValidationError

COMMITTEE = "union_hardship_fund.group_hardship_committee"


class UnionHardshipFund(models.Model):
    """How one union runs its fund: who owns the money, and the rules the
    committee follows. Everything here is a choice for that union."""
    _name = "union.hardship_fund"
    _description = "Hardship Fund"
    _inherit = ["mail.thread"]

    name = fields.Char(required=True, tracking=True)
    active = fields.Boolean(default=True)

    # ---- who runs it ----
    organization_type = fields.Selection(
        [("union", "The union itself"),
         ("separate", "A separate organization")],
        string="Run By", default="union", required=True, tracking=True)
    is_501c3 = fields.Boolean(
        string="501(c)(3) Charity", tracking=True,
        help="Turns on the complete case record: what the IRS expects a "
             "charity to keep about each person it helps.")
    company_id = fields.Many2one(
        "res.company", string="Books", required=True, tracking=True,
        default=lambda self: self.env.company,
        help="The company whose accounting holds the fund's money. A separate "
             "organization needs its own company here, with its own bank "
             "account and books.")
    currency_id = fields.Many2one(related="company_id.currency_id")

    # ---- the committee and its rules ----
    member_ids = fields.One2many(
        "union.hardship_committee_member", "fund_id", string="Committee",
        groups=COMMITTEE)
    require_agreement = fields.Boolean(
        string="Signed Agreement Needed", default=True, tracking=True,
        help="A committee member can't act on requests until the date they "
             "signed the confidentiality and conflict of interest agreement "
             "is entered.")
    approvals_required = fields.Integer(
        string="Votes Needed", default=2, required=True, tracking=True,
        help="How many matching votes approve or deny a request.")
    separate_payer = fields.Boolean(
        string="Payer Can't Have Voted", default=True, tracking=True,
        help="Someone who voted on a request can't also record its payment.")
    recuse_same_facility = fields.Boolean(
        string="Recuse Members From the Same Facility", tracking=True,
        help="Committee members are kept out of requests from people at "
             "their own facility. Needs enough members at other facilities.")
    require_case_record = fields.Boolean(
        string="Complete Case Record Needed", tracking=True,
        help="A request can't be approved until its Case Record is complete.")

    # ---- limits ----
    max_per_request = fields.Monetary(
        string="Most per Request", tracking=True, help="0 means no limit.")
    max_per_year = fields.Monetary(
        string="Most per Person in 12 Months", tracking=True,
        help="0 means no limit.")
    allow_overspend = fields.Boolean(
        string="Can Approve More Than the Fund Holds", tracking=True)

    # ---- accounting ----
    analytic_account_id = fields.Many2one(
        "account.analytic.account", string="Fund Tag", required=True,
        default=lambda self: self.env.ref(
            "union_hardship_fund.analytic_account_hardship_fund",
            raise_if_not_found=False),
        help="Entries with this analytic account, in the books above, make "
             "up the fund's balance.")
    disbursement_account_id = fields.Many2one(
        "account.account", string="Assistance Account", tracking=True,
        domain="[('company_ids', 'in', company_id), "
               "('account_type', 'in', ('expense', 'expense_direct_cost'))]",
        help="The expense account for money given out.")
    payment_account_id = fields.Many2one(
        "account.account", string="Paid From", tracking=True,
        domain="[('company_ids', 'in', company_id)]",
        help="The bank, outstanding payments or payable account that "
             "payments come out of.")
    journal_id = fields.Many2one(
        "account.journal", string="Journal", tracking=True,
        domain="[('company_id', '=', company_id), ('type', '=', 'general')]",
        help="Where payments are recorded. Left empty, the first "
             "miscellaneous journal is used.")
    balance = fields.Monetary(compute="_compute_balance", groups=COMMITTEE)
    committed = fields.Monetary(
        string="Approved, Not Paid", compute="_compute_balance",
        groups=COMMITTEE)
    available = fields.Monetary(compute="_compute_balance", groups=COMMITTEE)

    _approvals_positive = models.Constraint(
        "CHECK(approvals_required > 0)",
        "At least one vote is needed to decide a request.")

    @api.constrains("company_id", "disbursement_account_id",
                    "payment_account_id", "journal_id")
    def _check_books(self):
        for fund in self.sudo():
            accounts = fund.disbursement_account_id | fund.payment_account_id
            if (any(fund.company_id not in a.company_ids for a in accounts)
                    or fund.journal_id.company_id not in
                    (fund.company_id, self.env["res.company"])):
                raise ValidationError(self.env._(
                    "The accounts and journal have to belong to %s, the "
                    "company that keeps this fund's books.",
                    fund.company_id.name))

    @api.onchange("is_501c3")
    def _onchange_is_501c3(self):
        if self.is_501c3:
            self.organization_type = "separate"
            self.require_case_record = True
            self.require_agreement = True

    @api.onchange("company_id")
    def _onchange_company_id(self):
        self.disbursement_account_id = False
        self.payment_account_id = False
        self.journal_id = False

    def _compute_balance(self):
        # sudo: the committee sees the totals without accounting rights.
        Line = self.env["account.analytic.line"].sudo()
        Request = self.env["union.hardship_request"].sudo()
        for fund in self:
            fund.balance = sum(Line.search([
                ("auto_account_id", "=", fund.sudo().analytic_account_id.id),
                ("company_id", "=", fund.sudo().company_id.id),
            ]).mapped("amount"))
            fund.committed = sum(Request.search([
                ("fund_id", "=", fund.id), ("state", "=", "approved"),
            ]).mapped("amount_approved"))
            fund.available = fund.balance - fund.committed

    def _current_seats(self):
        """Committee members who may act today."""
        self.ensure_one()
        return self.sudo().member_ids.filtered("is_current")

    def _seat_of(self, user):
        return self._current_seats().filtered(lambda s: s.user_id == user)[:1]
