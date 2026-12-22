# -*- coding: utf-8 -*-
from odoo import fields, models


class PaymentTransaction(models.Model):
    _inherit = "payment.transaction"

    hardship_contribution_id = fields.Many2one(
        "union.hardship_contribution", string="Hardship Fund Contribution",
        readonly=True, index="btree_not_null", ondelete="restrict")
    hardship_plan_id = fields.Many2one(
        "union.hardship_plan", string="Card For", readonly=True,
        index="btree_not_null", ondelete="set null",
        help="The recurring contribution whose card is being changed.")

    def _post_process(self):
        """Dates are the fund's own: by UTC, a gift made in California on the
        evening of December 31 would land in the next tax year."""
        for fund, txs in self.grouped(lambda t: (
                t.hardship_contribution_id
                or t.source_transaction_id.hardship_contribution_id
                or t.hardship_plan_id).fund_id).items():
            if fund:
                txs = txs.with_context(tz=fund.timezone)
            super(PaymentTransaction, txs)._post_process()
            for tx in txs.filtered(lambda t: t.state == "done" and t.payment_id):
                if tx.operation == "refund":
                    contribution = tx.source_transaction_id.hardship_contribution_id
                    if contribution:
                        contribution._refunded(tx)
                elif tx.hardship_contribution_id:
                    tx.hardship_contribution_id._paid(tx)
            for tx in txs.filtered(lambda t: t.state == "done" and t.operation == "validation"):
                if tx.hardship_plan_id and tx.token_id:
                    tx.hardship_plan_id._use_card(tx.token_id)

    def _set_error(self, *args, **kwargs):
        txs = super()._set_error(*args, **kwargs)
        txs._hardship_recurring_failed()
        return txs

    def _set_canceled(self, *args, **kwargs):
        txs = super()._set_canceled(*args, **kwargs)
        txs._hardship_recurring_failed()
        return txs

    def _hardship_recurring_failed(self):
        """Also reached by a webhook, days later for a bank payment."""
        for tx in self.filtered(lambda t: t.operation == "offline"):
            tx.hardship_contribution_id.plan_id._charge_failed()
