# -*- coding: utf-8 -*-
import logging
import uuid
from datetime import timedelta

from dateutil.relativedelta import relativedelta

from odoo import api, fields, models, modules

_logger = logging.getLogger(__name__)
RETRY_DAYS = 3
MAX_FAILURES = 3
LATE_DAYS = 14  # a payment this late starts the schedule again from that day
REMIND_DAYS = 21  # notice given before a yearly payment
MONTHS = {"monthly": 1, "quarterly": 3, "yearly": 12}


class UnionHardshipPlan(models.Model):
    """Someone's recurring contribution."""
    _name = "union.hardship_plan"
    _description = "Recurring Hardship Fund Contribution"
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
    amount = fields.Monetary(string="Each Time", required=True, readonly=True)
    frequency = fields.Selection(
        [("monthly", "Monthly"), ("quarterly", "Quarterly"), ("yearly", "Annually")],
        default="monthly", required=True, readonly=True)
    state = fields.Selection(
        [("active", "Active"), ("paused", "Card Not Working"), ("stopped", "Stopped")],
        default="active", required=True, readonly=True)
    start_date = fields.Date(
        default=fields.Date.context_today, required=True, readonly=True)
    schedule_from = fields.Date(
        readonly=True, compute="_compute_schedule", store=True,
        help="Payments fall on this day of the month.")
    next_date = fields.Date(
        string="Next Payment", readonly=True, compute="_compute_schedule",
        store=True)
    reminded_for = fields.Date(readonly=True)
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
    def _compute_schedule(self):
        for plan in self:
            plan.schedule_from = plan.start_date
            plan.next_date = plan._date_after(plan.start_date)

    def _date_after(self, day):
        """The first payment date after `day`, counted from the start of the
        schedule so that the 31st doesn't drift to the 28th."""
        self.ensure_one()
        step = months = MONTHS[self.frequency]
        while self.schedule_from + relativedelta(months=months) <= day:
            months += step
        return self.schedule_from + relativedelta(months=months)

    def _every(self):
        self.ensure_one()
        return {"monthly": self.env._("every month"),
                "quarterly": self.env._("every three months"),
                "yearly": self.env._("every year")}[self.frequency]

    def action_stop(self):
        """For a contributor who asks a fund manager instead of using their link."""
        self.check_access("write")
        self.sudo()._stop()

    # ---- all of these are called in sudo ----

    def _stop(self):
        for plan in self:
            token = plan.token_id
            plan.write({"state": "stopped", "next_date": False, "token_id": False})
            plan._forget_card(token)
            plan._send("union_hardship_contributions.mail_template_stopped")

    def _forget_card(self, token):
        if token and not self.search_count([("token_id", "=", token.id)]):
            token.active = False

    def _use_card(self, token):
        """A new card, saved without taking a payment. The dates stay as they
        were, unless payments had stopped working: then one is due now."""
        self.ensure_one()
        old = self.token_id
        if self.state == "stopped":
            self._forget_card(token)
            return
        self.token_id = token
        if self.state == "paused" or self.failures:
            today = fields.Date.context_today(self)
            if self.state == "paused":
                self.schedule_from = today
            self.write({"state": "active", "failures": 0, "next_date": today})
        if old != token:
            self._forget_card(old)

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

    @api.model
    def _cron_remind(self):
        """A yearly payment is easily forgotten, so it's announced in time to
        change or stop it."""
        today = fields.Date.context_today(self)
        due = self.search([
            ("state", "=", "active"), ("frequency", "=", "yearly"), ("failures", "=", 0),
            ("next_date", ">", today), ("next_date", "<=", today + timedelta(days=REMIND_DAYS)),
            ("fund_id.contributions_open", "=", True)]).filtered(
            lambda plan: plan.reminded_for != plan.next_date)
        for done, plan in enumerate(due, 1):
            plan.reminded_for = plan.next_date
            plan._send("union_hardship_contributions.mail_template_reminder")
            self._commit(remaining=len(due) - done)

    def _commit(self, remaining=0):
        if not modules.module.current_test:
            self.env["ir.cron"]._commit_progress(1, remaining=remaining)

    def _charge(self, today):
        """Take one payment. The next date moves, and is saved, before
        the card is charged: if anything breaks halfway, the contributor may
        miss a payment but is never charged twice."""
        self.ensure_one()
        self.invalidate_recordset()
        if self.state != "active" or not self.next_date or self.next_date > today:
            return
        token = self.token_id
        if not token.active or token.provider_id.state == "disabled":
            self._charge_failed()  # they deleted the card, or the provider is off
            return
        if (today - self.next_date).days > LATE_DAYS:
            # Otherwise a yearly payment taken months late would soon be followed by another
            self.schedule_from = today
        self.next_date = self._date_after(today)
        contribution = self.env["union.hardship_contribution"].create({
            "fund_id": self.fund_id.id, "partner_id": self.partner_id.id,
            "contributor_name": self.contributor_name, "email": self.email,
            "amount": self.amount, "frequency": self.frequency, "plan_id": self.id})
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
            # this time. If it was, the provider's webhook completes it.
            _logger.exception(
                "Recurring hardship contribution %s: check payment %s with the "
                "provider", self.id, tx.reference)
            if not modules.module.current_test:
                self.env.cr.rollback()

    def _charge_succeeded(self):
        """Also reached when a payment first reported as failed turns out to
        have gone through: that cancels the retry."""
        self.failures = 0
        if self.state != "stopped":
            self.write({"state": "active", "next_date": self._date_after(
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
        return (f"{self.get_base_url()}/hardship-fund/recurring/{self.id}/"
                f"{self.sudo().access_token}")
