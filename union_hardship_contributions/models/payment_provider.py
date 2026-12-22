# -*- coding: utf-8 -*-
from odoo import models


class PaymentProvider(models.Model):
    _inherit = "payment.provider"

    def _is_tokenization_required(self, **kwargs):
        """A recurring contribution needs the card saved. It's in the context
        because providers' inline forms don't pass their arguments on."""
        return bool(self.env.context.get("hardship_recurring")) \
            or super()._is_tokenization_required(**kwargs)
