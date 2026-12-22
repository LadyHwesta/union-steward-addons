# -*- coding: utf-8 -*-
from datetime import timedelta

from odoo import Command, fields
from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import Form, tagged


@tagged("post_install", "-at_install")
class TestHardshipFund(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.user.write({"group_ids": [(4, cls.env.ref(g).id) for g in (
            "union_hardship_fund.group_hardship_manager",
            "union_base.group_union_steward", "base.group_erp_manager",
            "base.group_partner_manager")]})
        cls.company = cls.company_data["company"]
        cls.fund = cls.env["union.hardship_fund"].create({
            "name": "Test Fund", "company_id": cls.company.id,
            "disbursement_account_id": cls.company_data["default_account_expense"].id,
            "payment_account_id": cls.company_data["default_account_payable"].id})
        cls.tag = cls.fund.analytic_account_id
        cls.north, cls.south = cls.env["union.facility"].create([
            {"name": n, "employer_id": cls.env["res.partner"].create(
                {"name": f"{n} Health", "is_company": True}).id}
            for n in ("North", "South")])
        cls.member = cls.env["res.partner"].create({
            "name": "Jamie Chen", "union_facility_id": cls.north.id,
            "street": "1 Main St", "city": "Santa Rosa"})
        cls.chair = cls._seat("Chair", "chair", cls.north)
        cls.ann = cls._seat("Ann", "reviewer", cls.south)
        cls.bo = cls._seat("Bo", "reviewer", cls.south)
        cls.payer = cls._seat("Payer", "treasurer", cls.south)
        cls.steward = cls._user("Steward", "union_base.group_union_steward")

    @classmethod
    def _user(cls, name, *groups, **values):
        return cls.env["res.users"].with_context(no_reset_password=True).create({
            "name": name, "login": f"hf_{name.lower()}", "email": f"{name.lower()}@example.org",
            "company_id": cls.company.id, "company_ids": [(6, 0, cls.company.ids)],
            "group_ids": [(6, 0, [cls.env.ref(g).id for g in ("base.group_user", *groups)])],
            **values})

    @classmethod
    def _seat(cls, name, role, facility):
        user = cls._user(name, "union_hardship_fund.group_hardship_committee")
        user.partner_id.union_facility_id = facility
        cls.env["union.hardship_committee_member"].create({
            "fund_id": cls.fund.id, "partner_id": user.partner_id.id, "role": role,
            "date_start": "2026-01-01", "agreement_date": "2026-01-01"})
        return user

    def _contribute(self, amount, company_data=None):
        data = company_data or self.company_data
        self.env["account.move"].with_company(data["company"]).create({
            "move_type": "entry", "journal_id": data["default_journal_misc"].id,
            "date": "2027-01-01", "line_ids": [
                Command.create({"account_id": data["default_account_receivable"].id,
                                "debit": amount}),
                Command.create({"account_id": data["default_account_revenue"].id,
                                "credit": amount,
                                "analytic_distribution": {str(self.tag.id): 100.0}}),
            ]}).action_post()

    def _request(self, amount=300.0, user=None, **values):
        return self.env["union.hardship_request"].with_user(user or self.chair).create({
            "fund_id": self.fund.id, "partner_id": self.member.id,
            "amount_requested": amount, "reason": "Rent", **values})

    def _vote(self, request, user, decision="approve", no_conflict=True):
        self.env["union.hardship_vote_wizard"].with_user(user).create({
            "request_id": request.id, "decision": decision,
            "no_conflict": no_conflict}).action_vote()

    def _approved(self, amount=300.0):
        request = self._request(amount)
        request.action_review()
        self._vote(request, self.ann)
        self._vote(request, self.bo)
        return request

    # ---- deciding and paying ----

    def test_two_votes_then_someone_else_pays(self):
        self._contribute(1000.0)
        request = self._request()
        request.action_review()
        self.assertEqual(request.amount_approved, 300.0)
        self._vote(request, self.ann)
        self.assertEqual(request.state, "under_review")
        self._vote(request, self.bo)
        self.assertEqual(request.state, "approved")
        self.assertIn("Santa Rosa", request.recipient_address)
        self.assertEqual(self.fund.available, 700.0)
        self.assertEqual(request.sudo().activity_ids.user_id, self.payer)
        with self.assertRaises(UserError):
            request.with_user(self.chair).action_mark_paid()  # not the treasurer
        request.with_user(self.payer).action_mark_paid()
        self.assertEqual(request.state, "paid")
        move = request.sudo().disbursement_move_id
        self.assertEqual((move.state, move.company_id), ("posted", self.company))
        self.assertEqual(self.fund.balance, 700.0)
        self.assertEqual(request.sudo().paid_by_id, self.payer)

    def test_a_voter_cant_pay(self):
        self._contribute(1000.0)
        self.fund.member_ids.filtered(lambda s: s.user_id == self.payer).can_vote = True
        request = self._request()
        request.action_review()
        self._vote(request, self.ann)
        self._vote(request, self.payer)
        with self.assertRaises(UserError):
            request.with_user(self.payer).action_mark_paid()
        self.fund.separate_payer = False
        request.with_user(self.payer).action_mark_paid()
        self.assertEqual(request.state, "paid")

    def test_two_votes_to_deny(self):
        request = self._request()
        request.action_review()
        self._vote(request, self.ann, "deny")
        self._vote(request, self.bo, "deny")
        self.assertEqual(request.state, "denied")

    def test_changing_the_amount_restarts_the_vote(self):
        self._contribute(1000.0)
        request = self._request()
        request.action_review()
        self._vote(request, self.ann)
        request.with_user(self.bo).amount_approved = 200.0
        self.assertFalse(request.sudo().vote_ids)
        self.assertIn(self.ann, request.sudo().activity_ids.user_id)

    def test_status_only_moves_by_the_buttons(self):
        request = self._request()
        for user in (self.chair, self.payer):
            with self.assertRaises(AccessError):
                request.with_user(user).write({"state": "approved"})
        with self.assertRaises(AccessError):
            self._request(state="approved")
        with self.assertRaises(AccessError):
            self.env["union.hardship_vote"].with_user(self.ann).create({
                "request_id": request.id, "user_id": self.bo.id, "decision": "approve"})

    def test_a_decided_case_is_closed(self):
        self._contribute(1000.0)
        request = self._approved()
        with self.assertRaises(UserError):
            request.with_user(self.ann).amount_approved = 900.0
        with self.assertRaises(UserError):
            request.sudo().unlink()

    def test_limits(self):
        self._contribute(1000.0)
        self.fund.write({"max_per_request": 250.0})
        request = self._request()
        request.action_review()
        with self.assertRaises(UserError):
            self._vote(request, self.ann)
        self.fund.write({"max_per_request": 0, "max_per_year": 500.0})
        self._vote(request, self.ann)
        self._vote(request, self.bo)
        second = self._request(250.0)
        second.action_review()
        with self.assertRaises(UserError):
            self._vote(second, self.ann)

    def test_cant_promise_more_than_the_fund_holds(self):
        self._contribute(500.0)
        self._approved(300.0)
        request = self._request(300.0)
        request.action_review()
        with self.assertRaises(UserError):
            self._vote(request, self.ann)
        self.fund.allow_overspend = True
        self._vote(request, self.ann)

    def test_paying_needs_the_accounts(self):
        self._contribute(1000.0)
        self.fund.disbursement_account_id = False
        request = self._approved()
        with self.assertRaises(UserError):
            request.with_user(self.payer).action_mark_paid()

    def test_case_record_needed_for_a_charity(self):
        self._contribute(1000.0)
        with Form(self.fund) as form:
            form.is_501c3 = True
        self.assertTrue(self.fund.require_case_record)
        self.assertEqual(self.fund.organization_type, "separate")
        request = self._request()
        request.action_review()
        with self.assertRaises(UserError):
            self._vote(request, self.ann)
        request.write({"need_category": "housing", "verification": "Saw the lease",
                       "selection_basis": "Loss of housing", "relationship": "none"})
        self.assertFalse(request.case_missing)
        self._vote(request, self.ann)
        html = self.env["ir.actions.report"].with_user(self.ann)._render_qweb_html(
            "union_hardship_fund.report_case", request.ids)[0]
        self.assertIn(b"Loss of housing", html)

    # ---- recusal ----

    def test_recused_member_is_shut_out(self):
        request = self._request()
        request.action_review()
        request.with_user(self.bo).message_post(body="He's behind on rent")
        self.env["union.hardship_recuse_wizard"].with_user(self.ann).create({
            "request_id": request.id, "user_id": self.ann.id,
            "reason": "related"}).action_recuse()
        self.env.invalidate_all()
        for operation in ("read", "write"):
            self.assertFalse(request.with_user(self.ann).has_access(operation))
        Message = self.env["mail.message"]
        domain = [("model", "=", request._name), ("res_id", "=", request.id)]
        self.assertTrue(Message.with_user(self.bo).search(domain))
        # All that's left is their own: the recusal, and the to-do they had.
        seen = Message.with_user(self.ann).search(domain)
        self.assertNotIn("behind on rent", " ".join(seen.mapped("body")))
        self.assertFalse(seen.filtered(lambda m: self.ann.partner_id not in m.author_id | m.partner_ids))
        self.assertFalse(self.env["union.hardship_recusal"].with_user(self.ann).search(
            [("request_id", "=", request.id)]))
        self.assertNotIn(self.ann.partner_id, request.sudo().message_partner_ids)
        self.assertNotIn(self.ann, request.sudo().activity_ids.user_id)
        with self.assertRaises(AccessError):
            self._vote(request, self.ann)
        self.assertTrue(request.sudo().short_of_voters is False)  # chair and Bo remain

    def test_cant_recuse_someone_else(self):
        request = self._request()
        with self.assertRaises(AccessError):
            self.env["union.hardship_recuse_wizard"].with_user(self.bo).create({
                "request_id": request.id, "user_id": self.ann.id,
                "reason": "other"}).action_recuse()

    def test_own_request_is_recused_by_itself(self):
        request = self._request(user=self.ann, partner_id=self.ann.partner_id.id)
        with self.assertRaises(UserError):
            request.with_user(self.ann).action_review()
        request.with_user(self.bo).action_review()
        self.env.invalidate_all()
        self.assertFalse(request.with_user(self.ann).has_access("read"))

    def test_same_facility_rule(self):
        self.fund.recuse_same_facility = True
        request = self._request()
        with self.assertRaises(UserError):
            request.with_user(self.chair).action_review()  # North, like Jamie
        request.with_user(self.ann).action_review()
        self.assertEqual(request.sudo().recused_user_ids, self.chair)

    def test_voting_needs_the_no_conflict_statement(self):
        request = self._request()
        request.action_review()
        with self.assertRaises(UserError):
            self._vote(request, self.ann, no_conflict=False)

    def test_review_needs_enough_voters(self):
        self.fund.approvals_required = 4
        with self.assertRaises(UserError):
            self._request().action_review()

    def test_the_form_says_what_happens_next(self):
        request = self._request()
        self.assertIn("Start Review", request.next_step)
        request.action_review()
        self.assertIn("Your vote is needed", request.with_user(self.ann).next_step)
        self.assertNotIn("Your vote is needed", request.with_user(self.payer).next_step)
        self._vote(request, self.ann, "deny")
        self.env.invalidate_all()
        self.assertNotIn("Ann", request.next_step)
        self.assertIn("Bo", request.next_step)
        self._vote(request, self.bo, "deny")
        self.env.invalidate_all()
        self.assertFalse(request.next_step)

    def test_a_member_without_access_isnt_a_voter(self):
        """An agreement alone isn't enough: they couldn't open the request."""
        self._contribute(1000.0)
        self.fund.approvals_required = 3
        group = self.env.ref("union_hardship_fund.group_hardship_committee")
        self.bo.write({"group_ids": [(3, group.id)]})
        request = self._request()
        self.assertTrue(request.short_of_voters)
        self.assertIn("Bo (needs Give Access)", request.next_step)
        with self.assertRaisesRegex(UserError, "Bo"):
            request.action_review()
        self.fund.approvals_required = 2
        request.action_review()
        self._vote(request, self.ann)
        self.fund.member_ids.filtered(
            lambda s: s.partner_id == self.bo.partner_id).action_give_access()
        asked = request.sudo().activity_ids.user_id
        self.assertIn(self.bo, asked)
        self.assertNotIn(self.ann, asked)  # already voted

    def test_short_of_voters_names_the_conflicts(self):
        self.fund.approvals_required = 3
        request = self._request(partner_id=self.ann.partner_id.id)
        self.assertIn("conflict of interest: Ann.", request.next_step)

    def test_approved_without_a_treasurer_says_so(self):
        self._contribute(1000.0)
        request = self._approved()
        self.assertIn("treasurer pays", request.next_step)
        self.fund.member_ids.filtered(lambda s: s.role == "treasurer").role = "reviewer"
        self.env.invalidate_all()
        self.assertIn("no active treasurer", request.next_step)

    def test_one_person_can_run_a_small_fund(self):
        self._contribute(1000.0)
        self.fund.write({"approvals_required": 1, "separate_payer": False})
        self.fund.member_ids.filtered(lambda s: s.user_id == self.payer).can_vote = True
        request = self._request(user=self.payer)
        request.action_review()
        self._vote(request, self.payer)
        request.with_user(self.payer).action_mark_paid()
        self.assertEqual(request.state, "paid")

    # ---- stewards outside the committee ----

    def test_steward_submits_and_hears_the_outcome_only(self):
        self._contribute(1000.0)
        with Form(self.env["union.hardship_request"].with_user(self.steward)) as form:
            form.fund_id = self.fund
            form.partner_id = self.member
            form.amount_requested = 300.0
            form.reason = "Rent"
        request = form.record
        other = self._request()
        self.assertFalse(other.with_user(self.steward).has_access("read"))
        self.assertTrue(request.has_access("write"))
        request.with_user(self.chair).action_review()
        request.with_user(self.ann).message_post(body="Private discussion")
        self.env.invalidate_all()
        self.assertTrue(request.has_access("read"))
        self.assertFalse(request.has_access("write"))
        messages = self.env["mail.message"].with_user(self.steward).search(
            [("model", "=", request._name), ("res_id", "=", request.id)])
        self.assertFalse([m for m in messages if "Private" in (m.body or "")])
        with self.assertRaises(AccessError):
            request.read(["vote_ids"])
        self.assertNotIn(self.steward.partner_id, request.sudo().message_partner_ids)
        self._vote(request, self.ann)
        self._vote(request, self.bo)
        told = self.env["mail.message"].sudo().search([
            ("model", "=", request._name), ("res_id", "=", request.id),
            ("partner_ids", "in", self.steward.partner_id.ids)])
        self.assertIn("Approved", told.body)

    def test_committee_cant_open_other_union_files(self):
        for model in ("union.grievance", "union.weingarten_meeting", "union.direct_action"):
            if model in self.env:
                self.assertFalse(self.env[model].with_user(self.ann).has_access("read"), model)

    # ---- the committee ----

    def test_every_screen_opens(self):
        for user, models in (
                (self.ann, ("request", "committee_member", "fund", "vote_wizard", "recuse_wizard")),
                (self.steward, ("request",)), (self.env.user, ("committee_member", "fund"))):
            for model in models:
                Model = self.env[f"union.hardship_{model}"].with_user(user)
                views = Model.get_views([(False, v) for v in ("list", "form", "search")])
                fields_shown = set(views["models"][Model._name]["fields"]) & set(Model._fields)
                Model.search([], limit=5).read(list(fields_shown))

    def test_give_access_uses_the_same_contact(self):
        person = self.env["res.partner"].create(
            {"name": "New Person", "email": "new.person@example.org"})
        seat = self.env["union.hardship_committee_member"].create(
            {"fund_id": self.fund.id, "partner_id": person.id})
        with self.assertRaises(UserError):
            seat.action_give_access()  # no signed agreement yet
        seat.agreement_date = "2026-01-02"
        seat.with_context(no_reset_password=True).action_give_access()
        self.assertEqual(seat.user_id.partner_id, person)
        self.assertTrue(seat.can_open_requests and seat.is_current)
        with self.assertRaises(AccessError):
            seat.with_user(self.chair).action_give_access()
        user = seat.user_id
        seat.write({"date_start": "2026-01-02",
                    "date_end": fields.Date.today() - timedelta(days=2)})
        self.assertFalse(seat.is_current)
        self.env["union.hardship_committee_member"]._cron_end_terms()
        self.assertFalse(seat.active)
        self.assertFalse(user.active)

    def test_leaving_keeps_a_stewards_login(self):
        self.ann.write({"group_ids": [(4, self.env.ref("union_base.group_union_steward").id)]})
        self.fund.member_ids.filtered(lambda s: s.user_id == self.ann).active = False
        self.assertTrue(self.ann.active)
        self.assertFalse(self.ann.has_group("union_hardship_fund.group_hardship_committee"))

    def test_no_agreement_no_vote(self):
        self.fund.member_ids.filtered(lambda s: s.user_id == self.ann).agreement_date = False
        request = self._request()
        request.action_review()
        with self.assertRaises(UserError):
            self._vote(request, self.ann)

    # ---- separate books ----

    def test_separate_organization_keeps_its_own_books(self):
        other = self.setup_other_company()
        self._contribute(1000.0)
        self._contribute(400.0, other)
        self.assertEqual(self.fund.balance, 1000.0)
        with self.assertRaises(ValidationError):
            self.fund.company_id = other["company"]
        self.fund.write({
            "company_id": other["company"].id,
            "disbursement_account_id": other["default_account_expense"].id,
            "payment_account_id": other["default_account_payable"].id})
        self.env.invalidate_all()
        self.assertEqual(self.fund.balance, 400.0)
        request = self._approved()
        # The treasurer's login belongs to the union's company only.
        request.with_user(self.payer).action_mark_paid()
        self.assertEqual(request.sudo().disbursement_move_id.company_id, other["company"])
        self.assertEqual(self.fund.balance, 100.0)
