# -*- coding: utf-8 -*-
import uuid
from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools import email_normalize


class UnionHardshipContribution(models.Model):
    """One payment into the fund, or an attempt at one."""
    _name = "union.hardship_contribution"
    _description = "Hardship Fund Contribution"
    _order = "date desc, id desc"

    name = fields.Char(string="Number", readonly=True, copy=False, default="/")
    fund_id = fields.Many2one(
        "union.hardship_fund", required=True, readonly=True, ondelete="restrict")
    company_id = fields.Many2one(related="fund_id.company_id", store=True)
    currency_id = fields.Many2one(related="fund_id.currency_id")
    partner_id = fields.Many2one("res.partner", string="Contact", readonly=True)
    contributor_name = fields.Char(string="Contributor", required=True, readonly=True)
    email = fields.Char(required=True, readonly=True)
    amount = fields.Monetary(required=True, readonly=True)
    refunded_amount = fields.Monetary(string="Refunded", readonly=True)
    frequency = fields.Selection(
        [("once", "Once"), ("monthly", "Monthly"), ("quarterly", "Quarterly"),
         ("yearly", "Annually")], default="once", required=True, readonly=True)
    plan_id = fields.Many2one(
        "union.hardship_plan", string="Recurring Contribution", readonly=True,
        index="btree_not_null", ondelete="restrict")
    state = fields.Selection(
        [("draft", "Not Paid"), ("paid", "Paid"), ("refunded", "Refunded")],
        default="draft", required=True, readonly=True)
    date = fields.Date(
        default=fields.Date.context_today, required=True, readonly=True)
    transaction_ids = fields.One2many(
        "payment.transaction", "hardship_contribution_id", readonly=True,
        groups="account.group_account_invoice")
    move_ids = fields.Many2many(
        "account.move", string="Accounting Entries", readonly=True,
        groups="account.group_account_invoice")
    access_token = fields.Char(
        default=lambda self: uuid.uuid4().hex, required=True, readonly=True,
        copy=False, groups="base.group_system")

    _amount_positive = models.Constraint(
        "CHECK(amount > 0)", "A contribution has to be more than zero.")

    @api.ondelete(at_uninstall=False)
    def _unlink_only_unpaid(self):
        if any(c.state != "draft" for c in self):
            raise UserError(self.env._(
                "Paid contributions are part of the fund's records and can't "
                "be deleted."))

    @api.autovacuum
    def _gc_unpaid(self):
        """Forms someone filled in and never paid."""
        self.sudo().search([
            ("state", "=", "draft"), ("transaction_ids", "=", False),
            ("create_date", "<", fields.Datetime.now() - timedelta(days=7))]).unlink()

    # ---- all of these are called in sudo ----

    def _get_partner(self):
        """The contributor's contact, made only once they actually pay."""
        self.ensure_one()
        if not self.partner_id:
            email = email_normalize(self.email)
            Partner = self.env["res.partner"]
            self.partner_id = Partner.search([
                ("email_normalized", "=", email), ("is_company", "=", False),
                ("company_id", "in", (False, self.company_id.id))],
                order="id", limit=1) or Partner.create(
                {"name": self.contributor_name, "email": email})
        return self.partner_id

    def _every(self):
        return self.env["union.hardship_plan"].new({"frequency": self.frequency})._every()

    def _is_open_for_payment(self):
        """Not paid yet, and no payment on its way: nobody pays twice."""
        self.ensure_one()
        return self.state == "draft" and not self.transaction_ids.filtered(
            lambda tx: tx.state in ("pending", "authorized", "done"))

    def _paid(self, tx):
        self.ensure_one()
        if self.state != "draft":
            return
        today = fields.Date.context_today(self)
        self.write({
            "state": "paid", "date": today,
            "name": self.env["ir.sequence"].next_by_code(
                "union.hardship_contribution", sequence_date=today)})
        self._post_income(tx.payment_id, self.amount)
        if self.plan_id:
            self.plan_id._charge_succeeded()
        elif self.frequency != "once":
            self._start_plan(tx.token_id)
        self._send("union_hardship_contributions.mail_template_receipt")

    def _start_plan(self, token):
        if not token:
            # The provider took the payment without saving the card.
            self.frequency = "once"
            return
        self.plan_id = self.env["union.hardship_plan"].create({
            "fund_id": self.fund_id.id, "partner_id": self.partner_id.id,
            "contributor_name": self.contributor_name, "email": self.email,
            "amount": self.amount, "frequency": self.frequency, "token_id": token.id})

    def _refunded(self, tx):
        amount = abs(tx.amount)
        self.refunded_amount += amount
        self._post_income(tx.payment_id, -amount)
        if self.currency_id.compare_amounts(self.refunded_amount, self.amount) >= 0:
            self.state = "refunded"

    def _post_income(self, payment, amount):
        """The payment put the money in the bank and credited the contributor.
        This moves it from the contributor to the fund's income, with the
        fund's tag, and matches the two. A refund goes the other way."""
        fund = self.fund_id
        account = payment.destination_account_id
        partner = payment.partner_id
        label = self.env._("Hardship Fund contribution %s", self.name)
        move = self.env["account.move"].with_company(fund.company_id).create({
            "move_type": "entry", "ref": label, "partner_id": partner.id,
            "journal_id": fund._contribution_journal().id,
            "date": payment.date,
            "line_ids": [
                (0, 0, {"name": label, "partner_id": partner.id,
                        "account_id": account.id,
                        "debit": max(amount, 0.0), "credit": max(-amount, 0.0)}),
                (0, 0, {"name": label, "partner_id": partner.id,
                        "account_id": fund.contribution_account_id.id,
                        "debit": max(-amount, 0.0), "credit": max(amount, 0.0),
                        "analytic_distribution": {str(fund.analytic_account_id.id): 100.0}}),
            ]})
        move.action_post()
        self.move_ids |= move
        (move | payment.move_id).line_ids.filtered(
            lambda line: line.account_id == account and not line.reconciled).reconcile()

    def _send(self, template):
        self.env.ref(template).send_mail(self.id)
