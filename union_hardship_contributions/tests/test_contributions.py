# -*- coding: utf-8 -*-
from unittest.mock import patch

from dateutil.relativedelta import relativedelta
from freezegun import freeze_time

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import HttpCase, tagged

from odoo.addons.account_payment.tests.common import AccountPaymentCommon


@tagged("post_install", "-at_install")
class TestHardshipContributions(AccountPaymentCommon, HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.user.group_ids |= cls.env.ref("union_hardship_fund.group_hardship_manager")
        cls.env["union.hardship_fund"].search([]).contributions_open = False
        cls.fund = cls.env["union.hardship_fund"].create({
            "name": "Test Fund", "company_id": cls.company.id,
            "contribution_account_id": cls.company_data["default_account_revenue"].id,
            "contributions_open": True, "timezone": "America/Los_Angeles"})
        cls.provider.write({"allow_tokenization": True, "is_published": True})
        cls.payment_method.support_tokenization = True
        cls.Contribution = cls.env["union.hardship_contribution"].sudo()
        cls.Plan = cls.env["union.hardship_plan"].sudo()

    # ---- helpers ----

    def _form(self, **values):
        """Fill in the page as a visitor. Returns the page and the contribution."""
        before = self.Contribution.search([])
        page = self.url_open("/hardship-fund/contribute")
        token = page.text.split('name="csrf_token" value="')[1].split('"')[0]
        page = self.url_open("/hardship-fund/contribute", data={
            "csrf_token": token, "name": "Jo Rivera", "email": "Jo@Example.org",
            "amount": "25.0", "frequency": "once", **values})
        return page, self.Contribution.search([]) - before

    def _start_payment(self, contribution, **values):
        url = f"/hardship-fund/pay/{contribution.id}/{contribution.access_token}/transaction"
        return self.make_jsonrpc_request(url, {
            "provider_id": self.provider.id, "payment_method_id": self.payment_method.id,
            "token_id": None, "amount": contribution.amount, "flow": "direct",
            "tokenization_requested": False, "landing_route": "/", "is_validation": False,
            **values})

    def _finish(self, tx, token=True):
        if tx.tokenize and token:
            tx.token_id = self._create_token(partner_id=tx.partner_id.id)
        tx._set_done()
        tx._post_process()

    def _give(self, **values):
        _page, contribution = self._form(**values)
        self._start_payment(contribution)
        self._finish(contribution.transaction_ids)
        return contribution

    def _noon(self, day):
        """A plain day means midday in California."""
        return day if ":" in day else f"{day} 20:00:00"

    def _recurring(self, day, frequency, **values):
        with freeze_time(self._noon(day)):
            return self._give(frequency=frequency, **values).plan_id

    def _monthly(self, day="2026-01-31", **values):
        return self._recurring(day, "monthly", **values)

    def _charge(self, day, outcome="done"):
        """Run the daily job with a provider that answers `outcome`."""
        def answer(tx):
            if outcome == "done":
                tx._set_done()
            elif outcome == "declined":
                tx._set_error("Declined")
            elif outcome == "lost":
                raise ConnectionError("no answer")
        with freeze_time(self._noon(day)), patch.object(
                self.env.registry["payment.transaction"], "_send_payment_request", answer):
            self.Plan._cron_charge()

    def _mail(self, record):
        return self.env["mail.mail"].sudo().search([
            ("model", "=", record._name), ("res_id", "=", record.id)], order="id")

    # ---- giving ----

    def test_once(self):
        contribution = self._give()
        self.assertEqual((contribution.state, contribution.amount), ("paid", 25.0))
        self.assertTrue(contribution.name.startswith("HC/"))
        self.assertFalse(contribution.plan_id)
        self.assertEqual(self.fund.balance, 25.0)
        # Nothing is left owing on the contributor's account
        lines = (contribution.move_ids | contribution.transaction_ids.payment_id.move_id).line_ids
        self.assertTrue(all(lines.filtered(
            lambda l: l.account_id.account_type == "asset_receivable").mapped("reconciled")))
        mail = self._mail(contribution)
        self.assertEqual(mail.email_to or mail.recipient_ids.email, "jo@example.org")
        self.assertIn(contribution.name, mail.body_html)
        self.assertIn("aren't tax-deductible", mail.body_html)

    def test_receipt_when_deductible(self):
        self.fund.gifts_deductible = True
        self.assertIn("No goods or services", self._mail(self._give()).body_html)

    def test_new_years_eve_counts_for_the_old_year(self):
        plan = self._monthly("2027-01-01 03:00:00")  # 7 pm on December 31
        contribution = plan.contribution_ids
        day = fields.Date.to_date("2026-12-31")
        self.assertEqual(contribution.date, day)
        self.assertIn("/2026/", contribution.name)
        self.assertEqual(contribution.transaction_ids.payment_id.date, day)
        self.assertEqual(contribution.move_ids.date, day)
        self.assertEqual(plan.start_date, day)
        self._charge("2027-01-31 03:00:00")  # still the 30th there
        self.assertEqual(len(plan.contribution_ids), 1)
        self._charge("2027-01-31 20:00:00")
        self.assertEqual(len(plan.contribution_ids), 2)

    def test_time_zone_needed_to_open(self):
        with self.assertRaises(ValidationError):
            self.fund.timezone = False

    def test_processing_twice_books_once(self):
        contribution = self._give()
        contribution.transaction_ids._post_process()
        self.assertEqual(self.fund.balance, 25.0)
        self.assertEqual(len(self._mail(contribution)), 1)

    def test_cant_pay_twice(self):
        contribution = self._give()
        with self.assertRaises(Exception):
            self._start_payment(contribution)
        self.assertEqual(len(contribution.transaction_ids), 1)

    def test_the_browser_cant_change_the_amount(self):
        _page, contribution = self._form()
        self._start_payment(contribution, amount=1.0)
        self.assertEqual(contribution.transaction_ids.amount, 25.0)

    def test_wrong_link(self):
        _page, contribution = self._form()
        for path in (f"pay/{contribution.id}/wrong", "recurring/1/wrong", "recurring/1/wrong/card", "pay/999999/x"):
            self.assertEqual(self.url_open(f"/hardship-fund/{path}").status_code, 404, path)

    def test_bad_forms(self):
        for values in ({"name": ""}, {"email": "nope"}, {"amount": "1"}, {"amount": "nan"},
                       {"amount": "other", "other_amount": "abc"}, {"amount": "-20"},
                       {"amount": "inf"}, {"website": "http://spam.example"}):
            _page, contribution = self._form(**values)
            self.assertFalse(contribution, values)

    def test_other_amount(self):
        _page, contribution = self._form(amount="other", other_amount="$1,234.50")
        self.assertEqual(contribution.amount, 1234.5)

    def test_existing_contact_is_used_but_not_shown(self):
        partner = self.env["res.partner"].create({
            "name": "Jo", "email": "jo.known@example.org", "street": "9 Private Lane"})
        page, contribution = self._form(email="Jo.Known@example.org")
        self.assertIn("/hardship-fund/pay/", page.url)
        self.assertNotIn("Private Lane", page.text)
        self._start_payment(contribution)
        self.assertEqual(contribution.partner_id, partner)

    def test_closed(self):
        self.fund.contributions_open = False
        self.assertIn("open yet", self.url_open("/hardship-fund/contribute").text)
        with self.assertRaises(ValidationError):
            self.fund.write({"contribution_account_id": False, "contributions_open": True})

    def test_refund(self):
        contribution = self._give()
        tx = contribution.transaction_ids
        for amount, state, balance in ((10.0, "paid", 15.0), (15.0, "refunded", 0.0)):
            refund = tx._create_child_transaction(amount, is_refund=True)
            refund._set_done()
            refund._post_process()
            self.fund.invalidate_recordset(["balance"])
            self.assertEqual((contribution.state, self.fund.balance), (state, balance))

    # ---- recurring ----

    def test_monthly_dates_dont_drift(self):
        plan = self._monthly("2026-01-31")
        self.assertEqual(str(plan.next_date), "2026-02-28")
        self._charge("2026-02-27")
        self.assertEqual(len(plan.contribution_ids), 1)
        self._charge("2026-02-28")
        self.assertEqual(str(plan.next_date), "2026-03-31")
        self.assertEqual(plan.contribution_ids.mapped("state"), ["paid", "paid"])
        self.assertEqual(self.fund.balance, 50.0)

    def test_quarterly_and_yearly(self):
        quarterly = self._recurring("2025-11-30", "quarterly", email="q@example.org")
        yearly = self._recurring("2028-02-29", "yearly", email="y@example.org")
        self.assertEqual(str(quarterly.next_date), "2026-02-28")
        self.assertEqual(str(yearly.next_date), "2029-02-28")
        self._charge("2026-02-28")
        self.assertEqual(str(quarterly.next_date), "2026-05-30")
        self.assertEqual(quarterly.contribution_ids.mapped("frequency"), ["quarterly"] * 2)
        self.assertIn("every three months", self._mail(quarterly.contribution_ids[0]).body_html)
        self.assertEqual(len(yearly.contribution_ids), 1)
        self.assertAlmostEqual(self.fund.recurring_total, round(25 / 3 + 25 / 12, 2), 2)

    def test_made_up_frequency_is_once(self):
        self.assertEqual(self._form(frequency="hourly")[1].frequency, "once")

    def test_yearly_payment_is_announced_once(self):
        yearly = self._recurring("2026-01-31", "yearly")
        monthly = self._monthly("2027-01-05", email="m@example.org")
        for day, mails in (("2027-01-09", 0), ("2027-01-10", 1), ("2027-01-11", 1)):
            with freeze_time(self._noon(day)):
                self.Plan._cron_remind()
            self.assertEqual(len(self._mail(yearly)), mails, day)
        self.assertIn(yearly._manage_url(), self._mail(yearly).body_html)
        self.assertFalse(self._mail(monthly))
        self._charge("2027-01-31")
        with freeze_time("2028-01-15 20:00:00"):
            self.Plan._cron_remind()
        self.assertEqual(len(self._mail(yearly)), 2)

    def test_the_union_s_own_words(self):
        self.fund.write({"contribution_title": "Stand with a coworker",
                         "contribution_note": "<p>Our small print</p>",
                         "contribution_thanks": "<p>In solidarity</p>"})
        page, contribution = self._form()
        page = self.url_open("/hardship-fund/contribute")
        self.assertIn("Stand with a coworker", page.text)
        self.assertIn("Our small print", page.text)
        self._start_payment(contribution)
        self._finish(contribution.transaction_ids)
        thanks = self.url_open(
            f"/hardship-fund/pay/{contribution.id}/{contribution.access_token}/thanks")
        self.assertIn("In solidarity", thanks.text)
        self.assertIn("In solidarity", self._mail(contribution).body_html)

    def test_running_twice_charges_once(self):
        plan = self._monthly()
        self._charge("2026-02-28")
        self._charge("2026-02-28")
        self.assertEqual(len(plan.contribution_ids), 2)

    def test_months_off_arent_caught_up(self):
        plan = self._monthly()
        self._charge("2026-06-15")
        self.assertEqual(len(plan.contribution_ids), 2)
        self.assertEqual(str(plan.next_date), "2026-07-15")

    def test_declined_card(self):
        plan = self._monthly()
        self._charge("2026-02-28", "declined")
        self.assertEqual((plan.failures, str(plan.next_date)), (1, "2026-03-03"))
        self._charge("2026-03-03", "declined")
        self._charge("2026-03-06", "declined")
        self.assertEqual((plan.state, plan.next_date), ("paused", False))
        self.assertEqual(len(self._mail(plan)), 3)
        self._charge("2026-04-30")
        self.assertEqual(self.fund.balance, 25.0)

    def test_declined_then_paid(self):
        plan = self._monthly()
        self._charge("2026-02-28", "declined")
        self._charge("2026-03-03")
        self.assertEqual((plan.failures, str(plan.next_date)), (0, "2026-03-31"))

    def test_lost_answer_isnt_retried(self):
        """The card may have been charged, so it waits for next month."""
        plan = self._monthly()
        with self.assertLogs("odoo.addons.union_hardship_contributions", "ERROR"):
            self._charge("2026-02-28", "lost")
        self.assertEqual(str(plan.next_date), "2026-03-31")
        self._charge("2026-03-03")
        self.assertEqual(len(plan.contribution_ids), 2)
        # The provider's webhook later says it went through
        tx = plan.contribution_ids.transaction_ids.filtered(lambda t: t.operation == "offline")
        with freeze_time("2026-03-04"):
            self._finish(tx)
        self.assertEqual(self.fund.balance, 50.0)

    def test_late_success_cancels_the_retry(self):
        plan = self._monthly()
        self._charge("2026-02-28", "declined")
        tx = plan.contribution_ids.transaction_ids.filtered(lambda t: t.operation == "offline")
        with freeze_time("2026-03-01"):
            tx._set_done(extra_allowed_states=("error",))
            tx._post_process()
        self._charge("2026-03-03")
        self.assertEqual(len(plan.contribution_ids), 2)
        self.assertEqual(str(plan.next_date), "2026-03-31")

    def test_deleted_card_doesnt_stop_the_others(self):
        gone, fine = self._monthly(), self._monthly(email="b@example.org")
        gone.token_id.active = False
        self._charge("2026-02-28")
        self.assertEqual((gone.failures, len(fine.contribution_ids)), (1, 2))

    def test_card_not_saved(self):
        """Paid, but there's nothing to charge next month."""
        _page, contribution = self._form(frequency="monthly")
        self._start_payment(contribution)
        self.assertTrue(contribution.transaction_ids.tokenize)
        self._finish(contribution.transaction_ids, token=False)
        self.assertEqual((contribution.state, contribution.frequency), ("paid", "once"))
        self.assertFalse(contribution.plan_id)

    def test_closed_fund_charges_nobody(self):
        plan = self._monthly()
        self.fund.contributions_open = False
        self._charge("2026-02-28")
        self.assertEqual(len(plan.contribution_ids), 1)

    # ---- the contributor's own page ----

    def _post_recurring(self, plan, **values):
        url = f"/hardship-fund/recurring/{plan.id}/{plan.access_token}"
        token = self.url_open(url).text.split('name="csrf_token" value="')[1].split('"')[0]
        return self.url_open(url, data={"csrf_token": token, **values})

    def test_change_amount_and_stop(self):
        plan = self._monthly()
        self.assertIn(plan._manage_url(), self._mail(plan.contribution_ids).body_html)
        self._post_recurring(plan, action="amount", amount="1")
        self.assertEqual(plan.amount, 25.0)
        self._post_recurring(plan, action="amount", amount="40")
        self.assertEqual(plan.amount, 40.0)
        token = plan.token_id
        page = self._post_recurring(plan, action="stop")
        self.assertIn("No more payments", page.text)
        self.assertEqual((plan.state, token.active), ("stopped", False))
        self._charge("2026-02-28")
        self.assertEqual(len(plan.contribution_ids), 1)

    def _change_card(self, plan):
        page = self.url_open(f"/hardship-fund/recurring/{plan.id}/{plan.access_token}/card")
        self.assertIn("Use a different card", page.text)
        self.make_jsonrpc_request(
            f"/hardship-fund/recurring/{plan.id}/{plan.access_token}/card/transaction", {
                "provider_id": self.provider.id, "payment_method_id": self.payment_method.id,
                "token_id": None, "amount": None, "flow": "direct",
                "tokenization_requested": True, "landing_route": "/", "is_validation": True})
        tx = self.env["payment.transaction"].sudo().search([("hardship_plan_id", "=", plan.id)])
        self.assertEqual((tx.operation, tx.amount), ("validation", 0.0))
        self._finish(tx)
        return page

    def test_change_card_takes_no_payment(self):
        plan = self._recurring("2026-01-31", "yearly")
        old, due = plan.token_id, plan.next_date
        page = self._change_card(plan)
        self.assertIn("Nothing is taken today", page.text)
        self.assertNotEqual(plan.token_id, old)
        self.assertFalse(old.active)
        self.assertEqual((plan.state, plan.next_date), ("active", due))
        self.assertEqual(self.fund.balance, 25.0)
        self._charge("2027-01-31")
        self.fund.invalidate_recordset(["balance"])
        self.assertEqual(self.fund.balance, 50.0)

    def test_new_card_restarts_payments(self):
        plan = self._recurring("2025-01-31", "yearly")
        for day in ("2026-01-31", "2026-02-03", "2026-02-06"):
            self._charge(day, "declined")
        self.assertEqual(plan.state, "paused")
        with freeze_time("2026-11-10 20:00:00"):
            self._change_card(plan)
        self.assertEqual((plan.state, str(plan.next_date)), ("active", "2026-11-10"))
        self._charge("2026-11-11")
        self.assertEqual(self.fund.balance, 50.0)
        # A whole year of giving, not another payment in January
        self.assertEqual(str(plan.next_date), "2027-11-10")

    def test_card_for_a_stopped_plan(self):
        plan = self._monthly()
        plan._stop()
        page = self.url_open(f"/hardship-fund/recurring/{plan.id}/{plan.access_token}/card")
        self.assertIn("No more payments", page.text)

    # ---- who sees what ----

    def test_only_managers_see_contributors(self):
        contribution = self._monthly().contribution_ids
        plan = contribution.plan_id
        committee, manager = [self.env["res.users"].with_context(no_reset_password=True).create({
            "name": g, "login": g, "company_id": self.company.id,
            "company_ids": [(6, 0, self.company.ids)],
            "group_ids": [(6, 0, [self.env.ref("base.group_user").id, self.env.ref(
                f"union_hardship_fund.group_hardship_{g}").id])]}) for g in ("committee", "manager")]
        for record in (contribution, plan):
            with self.assertRaises(AccessError):
                record.with_user(committee).read(["contributor_name"])
            views = record.with_user(manager).get_views([(False, "list"), (False, "form"), (False, "search")])
            shown = set(views["models"][record._name]["fields"]) & set(record._fields)
            record.with_user(manager).read(list(shown))
            with self.assertRaises(AccessError):
                record.with_user(manager).read(["access_token"])
        self.fund.with_user(manager).read(["recurring_total", "contribution_url"])
        plan.with_user(manager).action_stop()
        self.assertEqual(plan.state, "stopped")

    def test_paid_contributions_stay(self):
        with self.assertRaises(UserError):
            self._give().unlink()

    def test_unpaid_forms_are_cleaned_up(self):
        _page, contribution = self._form()
        self.env.cr.execute("UPDATE union_hardship_contribution SET create_date = %s WHERE id = %s",
                            (fields.Datetime.now() - relativedelta(days=8), contribution.id))
        contribution.invalidate_recordset()
        self.Contribution._gc_unpaid()
        self.assertFalse(contribution.exists())
