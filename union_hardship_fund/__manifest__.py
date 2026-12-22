# -*- coding: utf-8 -*-
{
    "name": "Union Steward Suite - Hardship Fund",
    "version": "19.0.3.1.0",
    "category": "Association",
    "summary": "A member hardship fund with a committee, votes, recusals, "
               "case records and its own books",
    "description": """
Union Steward Suite - Hardship Fund
=====================================

A union's member hardship fund, run the way that union chooses.

* **Who runs it** - the union itself, or a separate organization with its own
  company and books, 501(c)(3) or not.
* **A committee** - each member with a role, a term and a signed agreement.
  Their access covers hardship requests and nothing else in the union's files.
* **Votes** - as many matching votes as the fund's rules ask for, with limits
  per request, per person and by what the fund holds.
* **Recusal** - someone who's recused can't vote on a request, open it or see
  its discussion.
* **Case records** - what the IRS expects a charity to keep about each person
  it helps, on the request and as a PDF.
* **Real accounting** - payments post to the fund's own books, and the balance
  is what those books say.
""",
    "author": "Tiesa",
    "license": "LGPL-3",
    "website": "https://github.com/LadyHwesta/union-steward-addons",
    "depends": ["union_base", "account"],
    "data": [
        "security/union_hardship_security.xml",
        "security/ir.model.access.csv",
        "data/union_hardship_fund_data.xml",
        "report/union_hardship_case_report.xml",
        "views/union_hardship_request_views.xml",
        "views/union_hardship_fund_views.xml",
        "views/union_menus.xml",
    ],
    "installable": True,
    "application": False,
}
