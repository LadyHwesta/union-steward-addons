# -*- coding: utf-8 -*-
{
    "name": "Union Steward Suite - Hardship Fund Contributions",
    "version": "19.0.1.0.0",
    "category": "Association",
    "summary": "One-time and recurring contributions to the hardship fund, online, "
               "with receipts and the fund's own books",
    "description": """
Union Steward Suite - Hardship Fund Contributions
==================================================

Collects contributions to the hardship fund on the union's website, separately
from payroll and the employer.

* **Once, monthly, quarterly or annually**, by card, through any Odoo payment provider that can
  save a card (Stripe, for example). Card details stay with the provider.
* **Contributors stay in charge** - every receipt for a recurring contribution
  has a link to change the amount or stop, with no login.
* **Your own words** - the title and texts are edited on the page itself or in
  Fund Settings, and building blocks can go above and below the form.
* **The fund's own books** - each payment posts as contribution income with the
  fund's tag, so the balance is right without typing anything.
* **Private** - only fund managers see who gave. The committee deciding on
  requests doesn't.
""",
    "author": "Tiesa",
    "license": "LGPL-3",
    "website": "https://github.com/LadyHwesta/union-steward-addons",
    "depends": ["union_hardship_fund", "account_payment", "website"],
    "data": [
        "security/ir.model.access.csv",
        "data/contribution_data.xml",
        "data/mail_templates.xml",
        "views/contribution_views.xml",
        "views/website_templates.xml",
    ],
    "installable": True,
    "application": False,
}
