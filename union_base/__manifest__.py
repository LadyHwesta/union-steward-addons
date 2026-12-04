# -*- coding: utf-8 -*-
{
    "name": "Union Steward Suite - Base",
    "version": "19.0.3.0.0",
    "category": "Association",
    "summary": "Members, stewards, contracts and bargaining units for a union local",
    "description": """
Union Steward Suite - Base
==========================

The foundation of the steward suite, for any union local. Nothing here is
specific to one union or contract: a contract pack (a small data-only
module) adds a real contract's details as data.

* **Contracts** - one record per collective bargaining agreement: the
  employer, its dates, its bargaining units, and its shift and
  differential terms. With ``union_grievance`` it also holds the
  contract's grievance procedure.
* **Members** - depends on OCA's ``membership`` module for its "Members"
  menu/action, distinct from core Customers. Dues usually come by payroll
  check-off rather than invoices, so a one-click **Mark Dues Current**
  records a year as paid without an invoice.
* **Facilities and bargaining units** - each facility has one or more
  bargaining units, each with its own contract (a hospital where the nurses
  and everyone else bargain separately has two). A member gets a facility
  and a unit; a facility with only one unit fills it in. Their unit shows
  their contract, and their shift shows the contract's differentials. A
  free-text job classification holds their actual title.
* **HR and management** - the employer's people, as contacts only: who
  reports to whom (with a Hierarchy view), which facilities they cover, and
  each facility's assigned HR rep. They never get a login or portal access,
  never follow anything, and are never filled in as a message's recipient:
  writing to them is always deliberate.
* **Stewards** - a flag plus which unit(s) they represent and when the
  employer was told in writing, with a Stewards menu filtered to them.
""",
    "author": "Tiesa",
    "license": "LGPL-3",
    "website": "https://github.com/LadyHwesta/union-steward-addons",
    "depends": ["membership", "contacts", "web_hierarchy"],
    "data": [
        "security/union_security.xml",
        "security/ir.model.access.csv",
        "data/union_dues_data.xml",
        "views/union_contract_views.xml",
        "views/union_facility_views.xml",
        "views/union_unit_views.xml",
        "views/res_partner_views.xml",
        "views/union_menus.xml",
    ],
    "installable": True,
    "application": True,
}
