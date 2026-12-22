# -*- coding: utf-8 -*-
from werkzeug.exceptions import NotFound

from odoo import http
from odoo.exceptions import ValidationError
from odoo.http import request
from odoo.tools import consteq, email_normalize

from odoo.addons.payment.controllers.portal import PaymentPortal

MANAGER = "union_hardship_fund.group_hardship_manager"


class HardshipContributions(PaymentPortal):

    # ---- finding things ----

    def _fund(self):
        """The fund taking contributions. Fund managers can look before it opens."""
        Fund = request.env["union.hardship_fund"].sudo()
        fund = Fund.search([("contributions_open", "=", True)], limit=1)
        if not fund and request.env.user.has_group(MANAGER):
            fund = Fund.search([("contribution_account_id", "!=", False)], limit=1)
        return fund

    def _by_token(self, model, record_id, token):
        record = request.env[model].sudo().browse(record_id).exists()
        if not record or not consteq(record.access_token, token):
            raise NotFound()
        return record

    def _amount(self, fund, text):
        """What someone typed, or None when it can't be used."""
        try:
            amount = fund.currency_id.round(float((text or "").replace(",", "").strip(" $")))
        except (ValueError, OverflowError):
            return None
        return amount if fund.contribution_min <= amount <= 100000 else None

    # ---- the form ----

    @http.route("/hardship-fund/contribute", type="http", auth="public",
                methods=["GET", "POST"], website=True, sitemap=False)
    def contribute(self, **post):
        fund = self._fund()
        if not fund:
            return request.render("union_hardship_contributions.closed")
        errors, values = [], {}
        plan = self._replaced_plan(post)
        if request.httprequest.method == "POST":
            values = {key: (post.get(key) or "").strip()[:200] for key in ("name", "email")}
            values["frequency"] = "monthly" if post.get("frequency") == "monthly" else "once"
            values["chosen"] = post.get("amount")
            values["other"] = post.get("other_amount")
            amount = self._amount(
                fund, values["other"] if values["chosen"] == "other" else values["chosen"])
            if not values["name"]:
                errors.append(request.env._("Enter your name."))
            if not email_normalize(values["email"]):
                errors.append(request.env._("Enter a working email address. Your receipt goes there."))
            if not amount:
                errors.append(request.env._(
                    "Enter an amount of at least %s.",
                    fund.currency_id.format(fund.contribution_min)))
            if post.get("website"):  # people can't see this field; robots fill it in
                raise NotFound()
            if not errors:
                contribution = request.env["union.hardship_contribution"].sudo().create({
                    "fund_id": fund.id, "contributor_name": values["name"],
                    "email": email_normalize(values["email"]), "amount": amount,
                    "monthly": values["frequency"] == "monthly",
                    "replaces_plan_id": plan.id})
                return request.redirect(
                    f"/hardship-fund/pay/{contribution.id}/{contribution.access_token}")
        elif plan:
            values = {"name": plan.contributor_name, "email": plan.email,
                      "frequency": "monthly", "chosen": "other", "other": f"{plan.amount:.2f}"}
        elif not request.env.user._is_public():
            values = {"name": request.env.user.name, "email": request.env.user.email}
        return request.render("union_hardship_contributions.contribute", {
            "fund": fund, "errors": errors, "values": values, "plan": plan,
            "amounts": fund._amounts()})

    def _replaced_plan(self, post):
        """Set when someone comes from their monthly page to change their card."""
        Plan = request.env["union.hardship_plan"].sudo()
        plan_id = self._cast_as_int(post.get("plan"))
        return self._by_token(Plan._name, plan_id, post.get("plan_token") or "") if plan_id else Plan

    # ---- paying ----

    @http.route("/hardship-fund/pay/<int:contribution_id>/<string:token>", type="http",
                auth="public", methods=["GET"], website=True, sitemap=False)
    def pay(self, contribution_id, token, **kwargs):
        contribution = self._by_token("union.hardship_contribution", contribution_id, token)
        path = f"/hardship-fund/pay/{contribution.id}/{token}"
        if not contribution._is_open_for_payment():
            return request.redirect(f"{path}/thanks")
        fund, monthly = contribution.fund_id, contribution.monthly
        # Never the contact found by email: its address would show on the form.
        partner = request.env.user.sudo().partner_id
        providers = request.env["payment.provider"].sudo().with_context(
            hardship_monthly=monthly)._get_compatible_providers(
            fund.company_id.id, partner.id, contribution.amount,
            currency_id=fund.currency_id.id, force_tokenization=monthly)
        methods = request.env["payment.method"].sudo()._get_compatible_payment_methods(
            providers.ids, partner.id, currency_id=fund.currency_id.id,
            force_tokenization=monthly)
        return request.render("union_hardship_contributions.pay", {
            "contribution": contribution, "fund": fund,
            "reference_prefix": fund._payment_prefix(),
            "amount": contribution.amount, "currency": fund.currency_id,
            "partner_id": partner.id, "providers_sudo": providers,
            "payment_methods_sudo": methods,
            "tokens_sudo": request.env["payment.token"],
            "show_tokenize_input_mapping": dict.fromkeys(providers.ids, False),
            "transaction_route": f"{path}/transaction",
            "landing_route": f"{path}/thanks",
            "access_token": token,
        })

    @http.route("/hardship-fund/pay/<int:contribution_id>/<string:token>/transaction",
                type="jsonrpc", auth="public", website=True)
    def pay_transaction(self, contribution_id, token, provider_id=None,
                        payment_method_id=None, flow=None, **kwargs):
        """The amount, person and account all come from the saved contribution,
        not from the browser."""
        contribution = self._by_token("union.hardship_contribution", contribution_id, token)
        fund = contribution.fund_id
        if not contribution.try_lock_for_update() or not contribution._is_open_for_payment():
            raise ValidationError(request.env._("This contribution is already paid."))
        provider = request.env["payment.provider"].sudo().browse(provider_id).exists()
        if flow not in ("direct", "redirect") or provider.company_id != fund.company_id:
            raise ValidationError(request.env._("This way of paying isn't available."))
        if contribution.monthly:
            method = request.env["payment.method"].sudo().browse(payment_method_id).exists()
            if not (provider.allow_tokenization and method.support_tokenization):
                raise ValidationError(request.env._(
                    "This way of paying can't be used for monthly contributions."))
            request.update_context(hardship_monthly=True)
        tx = self._create_transaction(
            provider_id=provider.id, payment_method_id=payment_method_id, token_id=None,
            amount=contribution.amount, currency_id=fund.currency_id.id,
            partner_id=contribution._get_partner().id, flow=flow,
            tokenization_requested=False,
            landing_route=f"/hardship-fund/pay/{contribution.id}/{token}/thanks",
            reference_prefix=fund._payment_prefix(),
            custom_create_values={"hardship_contribution_id": contribution.id})
        return tx._get_processing_values()

    @http.route("/hardship-fund/pay/<int:contribution_id>/<string:token>/thanks",
                type="http", auth="public", methods=["GET"], website=True, sitemap=False)
    def thanks(self, contribution_id, token, **kwargs):
        contribution = self._by_token("union.hardship_contribution", contribution_id, token)
        return request.render("union_hardship_contributions.thanks", {
            "contribution": contribution, "fund": contribution.fund_id,
            "plan": contribution.plan_id,
            "waiting": contribution.state == "draft" and not contribution._is_open_for_payment(),
            "pay_url": f"/hardship-fund/pay/{contribution.id}/{token}"})

    # ---- changing or stopping a monthly contribution ----

    @http.route("/hardship-fund/monthly/<int:plan_id>/<string:token>", type="http",
                auth="public", methods=["GET", "POST"], website=True, sitemap=False)
    def monthly(self, plan_id, token, action=None, amount=None, **kwargs):
        plan = self._by_token("union.hardship_plan", plan_id, token)
        message = error = None
        if request.httprequest.method == "POST" and plan.state != "stopped":
            if action == "stop":
                plan._stop()
            elif action == "amount":
                new = self._amount(plan.fund_id, amount)
                if new:
                    plan.amount = new
                    message = request.env._("Your monthly amount is now %s.",
                                            plan.currency_id.format(new))
                else:
                    error = request.env._(
                        "Enter an amount of at least %s.",
                        plan.currency_id.format(plan.fund_id.contribution_min))
        return request.render("union_hardship_contributions.monthly", {
            "plan": plan, "fund": plan.fund_id, "message": message, "error": error,
            "card_url": f"/hardship-fund/contribute?plan={plan.id}&plan_token={token}"})
