# -*- coding: utf-8 -*-
from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError
from odoo.tools import format_date, formatLang

from .union_hardship_fund import COMMITTEE
from .union_hardship_recusal import REASONS

# Only the methods below change these, never a direct write.
SYSTEM_FIELDS = {
    "state", "vote_ids", "recusal_ids", "recused_user_ids", "decision_date",
    "recipient_address", "disbursement_move_id", "paid_by_id", "paid_date",
    "name"}
# What the committee votes on: fixed once decided.
CASE_FIELDS = {
    "fund_id", "partner_id", "date_requested", "amount_requested",
    "amount_approved", "reason", "need_category", "verification",
    "selection_basis", "relationship", "relationship_details"}


class UnionHardshipRequest(models.Model):
    _name = "union.hardship_request"
    _description = "Union Hardship Fund Request"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "date_requested desc, id desc"

    name = fields.Char(string="Case Number", readonly=True, copy=False)
    fund_id = fields.Many2one(
        "union.hardship_fund", string="Fund", required=True, ondelete="restrict",
        default=lambda self: self.env["union.hardship_fund"].search([], limit=1))
    company_id = fields.Many2one(related="fund_id.company_id", store=True)
    currency_id = fields.Many2one(related="fund_id.currency_id")
    partner_id = fields.Many2one(
        "res.partner", string="Member", required=True, tracking=True)
    facility_id = fields.Many2one(
        "union.facility", related="partner_id.union_facility_id", store=True)
    date_requested = fields.Date(
        default=fields.Date.context_today, tracking=True)
    amount_requested = fields.Monetary(tracking=True)
    reason = fields.Text()
    state = fields.Selection(
        [("submitted", "Submitted"),
         ("under_review", "Under Review"),
         ("approved", "Approved"),
         ("denied", "Denied"),
         ("paid", "Paid"),
         ("withdrawn", "Withdrawn")],
        default="submitted", tracking=True, copy=False)
    amount_approved = fields.Monetary(tracking=True, copy=False)
    denial_reason = fields.Text(copy=False, groups=COMMITTEE)
    notes = fields.Text(copy=False, groups=COMMITTEE)

    # ---- the committee ----
    vote_ids = fields.One2many(
        "union.hardship_vote", "request_id", string="Votes", groups=COMMITTEE)
    recusal_ids = fields.One2many(
        "union.hardship_recusal", "request_id", string="Recused", groups=COMMITTEE)
    recused_user_ids = fields.Many2many(
        "res.users", "union_hardship_request_recused_rel", "request_id",
        "user_id", compute="_compute_recused_user_ids", store=True)
    decision_date = fields.Date(readonly=True, copy=False)
    vote_summary = fields.Char(
        string="Votes So Far", compute="_compute_voting", groups=COMMITTEE)
    short_of_voters = fields.Boolean(compute="_compute_voting", groups=COMMITTEE)
    my_vote_open = fields.Boolean(compute="_compute_voting")
    next_step = fields.Char(compute="_compute_voting", groups=COMMITTEE)

    # ---- the case record (Rev. Rul. 56-304) ----
    need_category = fields.Selection(
        [("medical", "Medical costs"),
         ("housing", "Rent or mortgage"),
         ("utilities", "Utilities"),
         ("food", "Food and essentials"),
         ("transportation", "Transportation"),
         ("lost_income", "Lost income"),
         ("funeral", "Funeral or bereavement"),
         ("disaster", "Fire, flood or other disaster"),
         ("other", "Other")],
        string="Purpose")
    verification = fields.Text(
        string="How the Need Was Checked", groups=COMMITTEE,
        help="What you saw or confirmed, such as a bill or a lease. Note that "
             "you saw it; don't attach medical records.")
    selection_basis = fields.Text(
        string="Why They Were Chosen", groups=COMMITTEE,
        help="Which of the fund's written criteria they meet.")
    relationship = fields.Selection(
        [("none", "No relationship"), ("yes", "Related: see details")],
        string="Relationship to the Fund's People", groups=COMMITTEE,
        help="Whether the member is related to the fund's members, officers, "
             "directors or major donors.")
    relationship_details = fields.Char(groups=COMMITTEE)
    recipient_address = fields.Text(
        string="Address When Approved", readonly=True, copy=False, groups=COMMITTEE)
    case_missing = fields.Char(
        string="Still Needed", compute="_compute_case_missing", groups=COMMITTEE)

    # ---- payment ----
    payment_reference = fields.Char(
        string="Check or Transfer Number", copy=False, groups=COMMITTEE)
    paid_by_id = fields.Many2one(
        "res.users", string="Payment Recorded By", readonly=True, copy=False,
        groups=COMMITTEE)
    paid_date = fields.Date(readonly=True, copy=False)
    disbursement_move_id = fields.Many2one(
        "account.move", string="Accounting Entry", readonly=True, copy=False,
        groups=COMMITTEE)
    fund_balance = fields.Monetary(related="fund_id.balance", groups=COMMITTEE)
    fund_available = fields.Monetary(related="fund_id.available", groups=COMMITTEE)

    # ---- computes ----

    @api.depends("partner_id.name", "date_requested")
    def _compute_display_name(self):
        for request in self:
            name = request.partner_id.name or self.env._("Hardship request")
            request.display_name = (
                self.env._("%(name)s, requested %(date)s", name=name,
                           date=format_date(self.env, request.date_requested))
                if request.date_requested else name)

    @api.depends("recusal_ids.user_id")
    def _compute_recused_user_ids(self):
        for request in self:
            request.recused_user_ids = request.recusal_ids.user_id

    @api.depends("vote_ids.decision", "recusal_ids", "state", "fund_id")
    @api.depends_context("uid")
    def _compute_voting(self):
        for request in self:
            case = request.sudo()
            votes = case.vote_ids
            need = case.fund_id.approvals_required
            request.vote_summary = self.env._(
                "%(yes)s to approve, %(no)s to deny (%(need)s needed)",
                yes=len(votes.filtered(lambda v: v.decision == "approve")),
                no=len(votes.filtered(lambda v: v.decision == "deny")), need=need)
            voters = case._eligible_voters() if case.fund_id else []
            request.short_of_voters = (
                case.state in ("submitted", "under_review") and len(voters) < need)
            request.my_vote_open = (
                case.state == "under_review" and self.env.user in (
                    voters.user_id if voters else self.env["res.users"]))
            request.next_step = case._next_step(voters, need) if case.fund_id else False

    @api.depends("partner_id.street", "partner_id.city", "need_category",
                 "reason", "verification", "selection_basis", "relationship",
                 "relationship_details", "amount_requested")
    def _compute_case_missing(self):
        for request in self:
            checks = [
                (request.partner_id.street and request.partner_id.city,
                 self.env._("the member's address")),
                (request.amount_requested, self.env._("the amount")),
                (request.need_category, self.env._("the purpose")),
                (request.reason, self.env._("the reason")),
                (request.verification, self.env._("how the need was checked")),
                (request.selection_basis, self.env._("why they were chosen")),
                (request.relationship and (
                    request.relationship == "none" or request.relationship_details),
                 self.env._("their relationship to the fund's people")),
            ]
            request.case_missing = ", ".join(label for ok, label in checks if not ok)

    def _next_step(self, voters, need):
        """What has to happen now, and who it's waiting for. Called in sudo."""
        self.ensure_one()
        _ = self.env._
        if self.state not in ("submitted", "under_review", "approved"):
            return False
        if self.state == "approved":
            if self.fund_id._current_seats().filtered(
                    lambda seat: seat.role == "treasurer" and seat.can_open_requests):
                return _("Approved. The treasurer pays the member, then clicks Mark Paid.")
            return _("Approved, but the fund has no active treasurer to pay it. "
                     "Add one in Hardship Fund > Committee.")
        lines = []
        if len(voters) < need:
            lines.append(_(
                "This fund needs %(need)s matching votes. Committee members "
                "who can vote on this request: %(have)s.",
                need=need, have=len(voters)))
            waiting = self._not_ready_voters()
            if waiting:
                lines.append(_("Not ready to vote: %s.", "; ".join(waiting)))
            conflicted = self.fund_id.member_ids.filtered(
                lambda s: s.active and s.can_vote and (self._conflict_of(s) or (
                    s.user_id and s.user_id in self.recused_user_ids)))
            if conflicted:
                lines.append(_("Can't vote because of a conflict of interest: %s.",
                               ", ".join(conflicted.partner_id.mapped("name"))))
            lines.append(_("Fix this in Hardship Fund > Committee, or change "
                           "Votes Needed in Fund Settings."))
        elif self.state == "submitted":
            lines.append(_("Voting isn't open yet. Click Start Review to open it."))
        if self.state == "under_review":
            voted = self.vote_ids.user_id
            if self.env.user in voters.user_id - voted:
                lines.append(_("Your vote is needed: click Vote to Approve or Vote to Deny."))
            left = voters.filtered(lambda s: s.user_id not in voted)
            if left:
                lines.append(_("Still to vote: %s.", ", ".join(left.partner_id.mapped("name"))))
            if self.fund_id.require_case_record and self.case_missing:
                lines.append(_("It can't be approved until the Case Record tab is complete."))
        return " ".join(lines)

    def _not_ready_voters(self):
        """Seats with a vote that can't use it yet, and why. Called in sudo."""
        _ = self.env._
        today = fields.Date.context_today(self)
        result = []
        for seat in self.fund_id.member_ids.filtered(lambda s: s.active and s.can_vote):
            if self._conflict_of(seat) or (
                    seat.user_id and seat.user_id in self.recused_user_ids):
                continue
            why = []
            if seat.date_start and seat.date_start > today:
                why.append(_("term hasn't started"))
            if seat.date_end and seat.date_end < today:
                why.append(_("term has ended"))
            if seat.fund_id.require_agreement and not seat.agreement_date:
                why.append(_("no Agreement Signed date"))
            if not seat.can_open_requests:
                why.append(_("needs Give Access"))
            if why:
                result.append(f"{seat.partner_id.name} ({', '.join(why)})")
        return result

    # ---- access ----

    def _mail_get_operation_for_mail_message_operation(self, message_operation):
        """Reading the messages takes the right to change the request. The
        steward who submitted it has that only until review starts, so the
        committee's discussion stays with the committee."""
        if message_operation == "read":
            return dict.fromkeys(self, "write")
        return super()._mail_get_operation_for_mail_message_operation(message_operation)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not self.env.su:
                if vals.get("state", "submitted") != "submitted":
                    raise AccessError(self.env._("A new request starts as Submitted."))
                for field in SYSTEM_FIELDS:
                    vals.pop(field, None)
            vals["name"] = self.env["ir.sequence"].sudo().next_by_code(
                "union.hardship_request")
        requests = super().create(vals_list)
        for request in requests:
            chairs = request.fund_id._current_seats().filtered(
                lambda s: s.role == "chair" and s.user_id
                and not request._conflict_of(s))
            for seat in chairs:
                request.sudo().activity_schedule(
                    "mail.mail_activity_data_todo", user_id=seat.user_id.id,
                    summary=self.env._("New hardship request: start the review"))
        return requests

    def write(self, vals):
        if not self.env.su:
            if SYSTEM_FIELDS & set(vals):
                raise AccessError(self.env._(
                    "Use the buttons at the top to move a request along."))
            changed = CASE_FIELDS & set(vals)
            if changed and any(r.state not in ("submitted", "under_review") for r in self):
                raise UserError(self.env._(
                    "This request has been decided, so its case record is "
                    "closed. Use the notes for anything new."))
            if ({"partner_id", "fund_id"} & set(vals)
                    and any(r.state != "submitted" for r in self)):
                raise UserError(self.env._(
                    "The member can't be changed once the review has started. "
                    "Withdraw this request and enter a new one."))
        amounts = {r.id: (r.amount_requested, r.amount_approved) for r in self}
        result = super().write(vals)
        for request in self.filtered(lambda r: r.state == "under_review"):
            if (amounts[request.id] != (request.amount_requested, request.amount_approved)
                    and request.sudo().vote_ids):
                request.sudo().vote_ids.unlink()
                request.sudo()._message_log(body=self.env._(
                    "The amount changed, so everyone votes again."))
                request._ask_for_votes()
        return result

    @api.ondelete(at_uninstall=False)
    def _unlink_only_undecided(self):
        if any(r.state not in ("submitted", "withdrawn") for r in self):
            raise UserError(self.env._(
                "Requests that have been reviewed are part of the fund's "
                "records and can't be deleted."))

    def _my_seat(self):
        """The current user's committee seat, or an error saying why not."""
        self.ensure_one()
        seat = self.fund_id._seat_of(self.env.user)
        if not seat:
            raise UserError(self.env._(
                "You aren't an active member of this fund's committee. Your "
                "term may have ended, or your signed agreement isn't entered."))
        reason = self._conflict_of(seat)
        if reason or self.env.user in self.sudo().recused_user_ids:
            raise UserError(self.env._(
                "You're recused from this request: %s.",
                dict(REASONS).get(reason) or self.env._("you have a conflict")))
        return seat

    def _conflict_of(self, seat):
        """A conflict the system can see for itself."""
        case = self.sudo()
        if seat.partner_id == case.partner_id:
            return "self"
        if (case.fund_id.recuse_same_facility and case.facility_id
                and seat.facility_id == case.facility_id):
            return "facility"
        return False

    def _eligible_voters(self):
        case = self.sudo()
        return case.fund_id._current_seats().filtered(
            lambda s: s.can_vote and s.can_open_requests
            and s.user_id not in case.recused_user_ids and not case._conflict_of(s))

    # ---- the steps ----

    def action_review(self):
        for request in self:
            request._my_seat()
            if request.state != "submitted":
                raise UserError(self.env._("Only a submitted request can go to review."))
            case = request.sudo()
            for seat in case.fund_id._current_seats().filtered("user_id"):
                reason = case._conflict_of(seat)
                if reason and seat.user_id not in case.recused_user_ids:
                    case._recuse(seat.user_id, reason)
            voters, need = case._eligible_voters(), case.fund_id.approvals_required
            if len(voters) < need:
                raise UserError(case._next_step(voters, need))
            # The submitter follows it by default: the discussion isn't theirs.
            submitter = case.create_uid.partner_id
            if submitter not in voters.partner_id:
                case.message_unsubscribe(submitter.ids)
            case.write({
                "state": "under_review",
                "amount_approved": case.amount_approved or case.amount_requested})
            case.activity_ids.unlink()
            request._ask_for_votes()

    def _ask_for_votes(self):
        for request in self.sudo():
            for seat in request._eligible_voters():
                if seat.user_id not in (
                        request.activity_ids.user_id | request.vote_ids.user_id):
                    request.activity_schedule(
                        "mail.mail_activity_data_todo", user_id=seat.user_id.id,
                        summary=self.env._("Vote on this hardship request"))

    def action_open_vote(self):
        self.ensure_one()
        self._my_seat()
        return self._open_wizard(
            "union.hardship_vote_wizard", self.env._("Your Vote"),
            default_decision=self.env.context.get("decision"))

    def action_open_recuse(self):
        self.ensure_one()
        return self._open_wizard(
            "union.hardship_recuse_wizard", self.env._("Recuse"),
            default_user_id=self.env.uid)

    def _open_wizard(self, model, title, **defaults):
        return {
            "type": "ir.actions.act_window", "res_model": model, "name": title,
            "view_mode": "form", "target": "new",
            "context": {"default_request_id": self.id, **defaults}}

    def _register_vote(self, decision, comment, no_conflict):
        self.ensure_one()
        seat = self._my_seat()
        if not seat.can_vote:
            raise UserError(self.env._("Your seat on the committee doesn't have a vote."))
        if self.state != "under_review":
            raise UserError(self.env._("Voting is open only while a request is under review."))
        if not no_conflict:
            raise UserError(self.env._(
                "Confirm that you have no conflict of interest, or recuse yourself."))
        if decision == "approve":
            self._check_can_approve()
        case = self.sudo()
        case.vote_ids.filtered(lambda v: v.user_id == self.env.user).unlink()
        case.env["union.hardship_vote"].create({
            "request_id": case.id, "user_id": self.env.uid, "decision": decision,
            "amount": case.amount_approved, "no_conflict": True, "comment": comment})
        case.activity_ids.filtered(lambda a: a.user_id == self.env.user).unlink()
        case._message_log(body=self.env._("Voted to approve.") if decision == "approve"
                          else self.env._("Voted to deny."))
        for outcome, state in (("approve", "approved"), ("deny", "denied")):
            matching = case.vote_ids.filtered(lambda v: v.decision == outcome)
            if len(matching) >= case.fund_id.approvals_required:
                case._decide(state)
                break

    def _check_can_approve(self):
        case = self.sudo()
        fund, amount = case.fund_id, case.amount_approved

        def money(value):
            return formatLang(self.env, value, currency_obj=case.currency_id)

        if amount <= 0:
            raise UserError(self.env._("Enter the amount to approve first."))
        if fund.require_case_record and case.case_missing:
            raise UserError(self.env._(
                "The case record isn't complete. Still needed: %s.", case.case_missing))
        if fund.max_per_request and amount > fund.max_per_request:
            raise UserError(self.env._(
                "The most this fund gives per request is %s.", money(fund.max_per_request)))
        if fund.max_per_year:
            since = fields.Date.context_today(self) - timedelta(days=365)
            earlier = sum(self.sudo().search([
                ("fund_id", "=", fund.id), ("partner_id", "=", case.partner_id.id),
                ("state", "in", ("approved", "paid")), ("decision_date", ">", since),
                ("id", "!=", case.id)]).mapped("amount_approved"))
            if earlier + amount > fund.max_per_year:
                raise UserError(self.env._(
                    "This member has already had %(earlier)s in the last 12 months. "
                    "The most this fund gives is %(limit)s.",
                    earlier=money(earlier), limit=money(fund.max_per_year)))
        if not fund.allow_overspend and amount > fund.available:
            raise UserError(self.env._(
                "The fund has %s available, after requests already approved.",
                money(fund.available)))

    def _decide(self, state):
        self.ensure_one()
        values = {"state": state, "decision_date": fields.Date.context_today(self)}
        if state == "approved":
            values["recipient_address"] = self.partner_id._display_address(
                without_company=True).strip()
        self.write(values)
        self.activity_ids.unlink()
        if state == "approved":
            for seat in self.fund_id._current_seats().filtered(
                    lambda s: s.role == "treasurer" and s.user_id
                    and s.user_id not in self.recused_user_ids):
                self.activity_schedule(
                    "mail.mail_activity_data_todo", user_id=seat.user_id.id,
                    summary=self.env._("Pay this approved hardship request"))
        self._tell_submitter()

    def _tell_submitter(self):
        """The outcome only: the reasons stay with the committee."""
        submitter = self.create_uid
        if submitter.active and submitter not in self.recused_user_ids \
                and submitter != self.env.user:
            state = dict(self._fields["state"]._description_selection(self.env))[self.state]
            self.message_notify(
                partner_ids=submitter.partner_id.ids,
                subject=self.env._("Hardship request: %s", state),
                body=self.env._("The request you entered for %(name)s is now: %(state)s.",
                                name=self.partner_id.name, state=state))

    def _recuse(self, user, reason, note=False):
        """Called in sudo."""
        self.ensure_one()
        if user in self.recused_user_ids:
            raise UserError(self.env._("%s is already recused.", user.name))
        self.vote_ids.filtered(lambda v: v.user_id == user).unlink()
        self.activity_ids.filtered(lambda a: a.user_id == user).unlink()
        self.message_unsubscribe(user.partner_id.ids)
        self.env["union.hardship_recusal"].create({
            "request_id": self.id, "user_id": user.id, "reason": reason, "note": note})
        self._message_log(body=self.env._(
            "%(name)s is recused: %(reason)s.", name=user.name,
            reason=dict(REASONS)[reason]))

    def action_withdraw(self):
        for request in self:
            if request.create_uid != self.env.user:
                request._my_seat()
            if request.state not in ("submitted", "under_review", "approved"):
                raise UserError(self.env._("This request is already closed."))
            case = request.sudo()
            case.state = "withdrawn"
            case.activity_ids.unlink()

    def action_mark_paid(self):
        for request in self:
            seat = request._my_seat()
            if request.state != "approved":
                raise UserError(self.env._("Only an approved request can be marked paid."))
            if seat.role != "treasurer" and not self.env.user.has_group(
                    "account.group_account_invoice"):
                raise UserError(self.env._(
                    "The treasurer records payments, or a committee member "
                    "with accounting rights."))
            case = request.sudo()
            fund = case.fund_id
            if fund.separate_payer and self.env.user in case.vote_ids.user_id:
                raise UserError(self.env._(
                    "You voted on this request, so someone else has to record "
                    "the payment. A small committee can turn this rule off in "
                    "Fund Settings: Payer Can't Have Voted."))
            if not fund.allow_overspend and case.amount_approved > fund.balance:
                raise UserError(self.env._("The fund doesn't hold enough to pay this."))
            move = case._post_disbursement()
            case.write({
                "disbursement_move_id": move.id, "state": "paid",
                "paid_by_id": self.env.uid,
                "paid_date": fields.Date.context_today(self)})
            case.activity_ids.unlink()
            case._tell_submitter()

    def _post_disbursement(self):
        self.ensure_one()
        fund = self.fund_id
        company = fund.company_id
        if not (fund.disbursement_account_id and fund.payment_account_id):
            raise UserError(self.env._(
                "Choose the fund's two accounts first, in Union > Hardship "
                "Fund > Fund Settings."))
        journal = fund.journal_id or self.env["account.journal"].search(
            [("type", "=", "general"), ("company_id", "=", company.id)], limit=1)
        if not journal:
            raise UserError(self.env._(
                "No miscellaneous-operations journal found for %s.",
                company.display_name))
        label = " ".join(filter(None, [self.name, self.payment_reference]))
        move = self.env["account.move"].with_company(company).create({
            "move_type": "entry",
            "journal_id": journal.id,
            "date": fields.Date.context_today(self),
            "ref": label,
            "partner_id": self.partner_id.id,
            "line_ids": [
                (0, 0, {
                    "account_id": fund.disbursement_account_id.id,
                    "partner_id": self.partner_id.id, "name": label,
                    "debit": self.amount_approved, "credit": 0.0,
                    "analytic_distribution": {str(fund.analytic_account_id.id): 100.0},
                }),
                (0, 0, {
                    "account_id": fund.payment_account_id.id,
                    "partner_id": self.partner_id.id, "name": label,
                    "debit": 0.0, "credit": self.amount_approved,
                }),
            ],
        })
        move.action_post()
        return move
