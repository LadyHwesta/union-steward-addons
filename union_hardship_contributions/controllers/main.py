# -*- coding: utf-8 -*-
from werkzeug.exceptions import NotFound

from odoo import http
from odoo.exceptions import ValidationError
from odoo.http import request
from odoo.tools import consteq, email_normalize

from odoo.addons.payment.controllers.portal import PaymentPortal

from ..models.union_hardship_plan import MONTHS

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
        if request.httprequest.method == "POST":
            values = {key: (post.get(key) or "").strip()[:200] for key in ("name", "email")}
            values["frequency"] = post.get("frequency") if post.get("frequency") in MONTHS else "once"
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
                    "frequency": values["frequency"]})
                return request.redirect(
                    f"/hardship-fund/pay/{contribution.id}/{contribution.access_token}")
        elif not request.env.user._is_public():
            values = {"name": request.env.user.name, "email": request.env.user.email}
        return request.render("union_hardship_contributions.contribute", {
            "fund": fund, "errors": errors, "values": values,
            "amounts": fund._amounts()})

    # ---- paying ----

    @http.route("/hardship-fund/pay/<int:contribution_id>/<string:token>", type="http",
                auth="public", methods=["GET"], website=True, sitemap=False)
    def pay(self, contribution_id, token, **kwargs):
        contribution = self._by_token("union.hardship_contribution", contribution_id, token)
        path = f"/hardship-fund/pay/{contribution.id}/{token}"
        if not contribution._is_open_for_payment():
            return request.redirect(f"{path}/thanks")
        return request.render("union_hardship_contributions.pay", {
            "contribution": contribution,
            **self._payment_form(contribution.fund_id, token, path, f"{path}/thanks",
                                 amount=contribution.amount,
                                 save_card=contribution.frequency != "once")})

    def _payment_form(self, fund, token, path, landing_route, amount=0.0, save_card=True):
        """What Odoo's payment form needs. Without an amount it only saves a card."""
        # Never the contact found by email: its address would show on the form.
        partner = request.env.user.sudo().partner_id
        providers = request.env["payment.provider"].sudo().with_context(
            hardship_recurring=save_card)._get_compatible_providers(
            fund.company_id.id, partner.id, amount, currency_id=fund.currency_id.id,
            force_tokenization=save_card, is_validation=not amount)
        methods = request.env["payment.method"].sudo()._get_compatible_payment_methods(
            providers.ids, partner.id, currency_id=fund.currency_id.id,
            force_tokenization=save_card)
        return {
            "fund": fund, "mode": "payment" if amount else "validation",
            "reference_prefix": fund._payment_prefix(),
            "amount": amount or None, "currency": fund.currency_id if amount else None,
            "partner_id": partner.id, "providers_sudo": providers,
            "payment_methods_sudo": methods,
            "tokens_sudo": request.env["payment.token"],
            "show_tokenize_input_mapping": dict.fromkeys(providers.ids, False),
            "transaction_route": f"{path}/transaction", "landing_route": landing_route,
            "access_token": token}

    def _check_provider(self, fund, provider_id, payment_method_id, flow, save_card):
        provider = request.env["payment.provider"].sudo().browse(provider_id).exists()
        if flow not in ("direct", "redirect") or provider.company_id != fund.company_id:
            raise ValidationError(request.env._("This way of paying isn't available."))
        if save_card:
            method = request.env["payment.method"].sudo().browse(payment_method_id).exists()
            if not (provider.allow_tokenization and method.support_tokenization):
                raise ValidationError(request.env._(
                    "This way of paying can't be used for recurring contributions."))
            request.update_context(hardship_recurring=True)
        return provider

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
        provider = self._check_provider(
            fund, provider_id, payment_method_id, flow, contribution.frequency != "once")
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

    # ---- changing or stopping a recurring contribution ----

    @http.route("/hardship-fund/recurring/<int:plan_id>/<string:token>", type="http",
                auth="public", methods=["GET", "POST"], website=True, sitemap=False)
    def recurring(self, plan_id, token, action=None, amount=None, **kwargs):
        plan = self._by_token("union.hardship_plan", plan_id, token)
        message = error = None
        if request.httprequest.method == "POST" and plan.state != "stopped":
            if action == "stop":
                plan._stop()
            elif action == "amount":
                new = self._amount(plan.fund_id, amount)
                if new:
                    plan.amount = new
                    message = request.env._("You now give %s each time.",
                                            plan.currency_id.format(new))
                else:
                    error = request.env._(
                        "Enter an amount of at least %s.",
                        plan.currency_id.format(plan.fund_id.contribution_min))
        return request.render("union_hardship_contributions.recurring", {
            "plan": plan, "fund": plan.fund_id, "message": message, "error": error,
            "card_url": f"/hardship-fund/recurring/{plan.id}/{token}/card"})

    @http.route("/hardship-fund/recurring/<int:plan_id>/<string:token>/card", type="http",
                auth="public", methods=["GET"], website=True, sitemap=False)
    def card(self, plan_id, token, **kwargs):
        plan = self._by_token("union.hardship_plan", plan_id, token)
        page = f"/hardship-fund/recurring/{plan.id}/{token}"
        if plan.state == "stopped":
            return request.redirect(page)
        return request.render("union_hardship_contributions.card", {
            "plan": plan, "page_url": page,
            **self._payment_form(plan.fund_id, token, f"{page}/card", page)})

    @http.route("/hardship-fund/recurring/<int:plan_id>/<string:token>/card/transaction",
                type="jsonrpc", auth="public", website=True)
    def card_transaction(self, plan_id, token, provider_id=None,
                         payment_method_id=None, flow=None, **kwargs):
        plan = self._by_token("union.hardship_plan", plan_id, token)
        if plan.state == "stopped":
            raise ValidationError(request.env._("This contribution has stopped."))
        provider = self._check_provider(
            plan.fund_id, provider_id, payment_method_id, flow, save_card=True)
        tx = self._create_transaction(
            provider_id=provider.id, payment_method_id=payment_method_id, token_id=None,
            amount=None, currency_id=None, partner_id=plan.partner_id.id, flow=flow,
            tokenization_requested=True, is_validation=True,
            landing_route=f"/hardship-fund/recurring/{plan.id}/{token}",
            reference_prefix=plan.fund_id._payment_prefix(),
            custom_create_values={"hardship_plan_id": plan.id})
        return tx._get_processing_values()
