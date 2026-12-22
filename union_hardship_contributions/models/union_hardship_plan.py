# -*- coding: utf-8 -*-
import logging
import uuid
from datetime import timedelta

from dateutil.relativedelta import relativedelta

from odoo import api, fields, models, modules

_logger = logging.getLogger(__name__)
RETRY_DAYS = 3
MAX_FAILURES = 3


class UnionHardshipPlan(models.Model):
    """Someone's monthly contribution."""
    _name = "union.hardship_plan"
    _description = "Monthly Hardship Fund Contribution"
    _rec_name = "contributor_name"
    _order = "state, next_date, id"

    fund_id = fields.Many2one(
        "union.hardship_fund", required=True, readonly=True, ondelete="restrict")
    company_id = fields.Many2one(related="fund_id.company_id", store=True)
    currency_id = fields.Many2one(related="fund_id.currency_id")
    partner_id = fields.Many2one(
        "res.partner", string="Contact", required=True, readonly=True)
    contributor_name = fields.Char(string="Contributor", required=True, readonly=True)
    email = fields.Char(required=True, readonly=True)
    amount = fields.Monetary(string="Each Month", required=True, readonly=True)
    state = fields.Selection(
        [("active", "Active"), ("paused", "Card Not Working"), ("stopped", "Stopped")],
        default="active", required=True, readonly=True)
    start_date = fields.Date(
        default=fields.Date.context_today, required=True, readonly=True)
    next_date = fields.Date(
        string="Next Payment", readonly=True, compute="_compute_next_date",
        store=True)
    failures = fields.Integer(string="Failed Attempts", readonly=True)
    token_id = fields.Many2one(
        "payment.token", readonly=True, ondelete="restrict",
        groups="account.group_account_invoice")
    contribution_ids = fields.One2many(
        "union.hardship_contribution", "plan_id", string="Payments", readonly=True)
    access_token = fields.Char(
        default=lambda self: uuid.uuid4().hex, required=True, readonly=True,
        copy=False, groups="base.group_system")

    @api.depends("start_date")
    def _compute_next_date(self):
        for plan in self:
            plan.next_date = plan._month_after(plan.start_date)

    def _month_after(self, day):
        """The first monthly date after `day`, counted from the start date so
        that the 31st doesn't drift to the 28th."""
        self.ensure_one()
        months = 1
        while self.start_date + relativedelta(months=months) <= day:
            months += 1
        return self.start_date + relativedelta(months=months)

    def action_stop(self):
        """For a contributor who asks a fund manager instead of using their link."""
        self.check_access("write")
        self.sudo()._stop()

    # ---- all of these are called in sudo ----

    def _stop(self):
        for plan in self:
            token = plan.token_id
            plan.write({"state": "stopped", "next_date": False, "token_id": False})
            if token and not self.search_count([("token_id", "=", token.id)]):
                token.active = False  # forget the card
            plan._send("union_hardship_contributions.mail_template_stopped")

    @api.model
    def _cron_charge(self):
        # A day extra, for funds whose time zone is ahead of the server's
        tomorrow = fields.Date.context_today(self) + timedelta(days=1)
        due = self.search([("state", "=", "active"), ("next_date", "<=", tomorrow)])
        for done, plan in enumerate(due, 1):
            plan = plan.with_context(tz=plan.fund_id.timezone)
            today = fields.Date.context_today(plan)
            if (plan.next_date <= today and plan.fund_id.contributions_open
                    and plan.try_lock_for_update()):
                plan._charge(today)
            self._commit(remaining=len(due) - done)

    def _commit(self, remaining=0):
        if not modules.module.current_test:
            self.env["ir.cron"]._commit_progress(1, remaining=remaining)

    def _charge(self, today):
        """Take one month's payment. The next date moves, and is saved, before
        the card is charged: if anything breaks halfway, the contributor may
        miss a month but is never charged twice."""
        self.ensure_one()
        self.invalidate_recordset()
        if self.state != "active" or not self.next_date or self.next_date > today:
            return
        token = self.token_id
        if not token.active or token.provider_id.state == "disabled":
            self._charge_failed()  # they deleted the card, or the provider is off
            return
        self.next_date = self._month_after(today)
        contribution = self.env["union.hardship_contribution"].create({
            "fund_id": self.fund_id.id, "partner_id": self.partner_id.id,
            "contributor_name": self.contributor_name, "email": self.email,
            "amount": self.amount, "monthly": True, "plan_id": self.id})
        Tx = self.env["payment.transaction"].with_company(self.company_id)
        tx = Tx.create({
            "provider_id": token.provider_id.id,
            "payment_method_id": token.payment_method_id.id,
            "reference": Tx._compute_reference(
                token.provider_id.code, prefix=self.fund_id._payment_prefix()),
            "amount": self.amount, "currency_id": self.currency_id.id,
            "partner_id": self.partner_id.id, "token_id": token.id,
            "operation": "offline", "hardship_contribution_id": contribution.id})
        self._commit(remaining=1)
        try:
            tx._charge_with_token()
            if tx.state == "done":
                tx._post_process()
        except Exception:  # one contributor's problem mustn't stop the others
            # The money may or may not have been taken, so it isn't tried again
            # this month. If it was, the provider's webhook completes it.
            _logger.exception(
                "Monthly hardship contribution %s: check payment %s with the "
                "provider", self.id, tx.reference)
            if not modules.module.current_test:
                self.env.cr.rollback()

    def _charge_succeeded(self):
        """Also reached when a payment first reported as failed turns out to
        have gone through: that cancels the retry."""
        self.failures = 0
        if self.state != "stopped":
            self.write({"state": "active", "next_date": self._month_after(
                fields.Date.context_today(self))})

    def _charge_failed(self):
        for plan in self.filtered(lambda p: p.state == "active"):
            plan = plan.with_context(tz=plan.fund_id.timezone)
            plan.failures += 1
            if plan.failures >= MAX_FAILURES:
                plan.write({"state": "paused", "next_date": False})
            else:
                plan.next_date = fields.Date.context_today(plan) + timedelta(days=RETRY_DAYS)
            plan._send("union_hardship_contributions.mail_template_failed")

    def _send(self, template):
        self.ensure_one()
        self.env.ref(template).send_mail(self.id)

    def _manage_url(self):
        self.ensure_one()
        return (f"{self.get_base_url()}/hardship-fund/monthly/{self.id}/"
                f"{self.sudo().access_token}")
