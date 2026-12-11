# -*- coding: utf-8 -*-
{
    "name": "Union Steward Suite - Direct Actions",
    "version": "19.0.2.2.0",
    "category": "Association",
    "summary": "Track pickets, rallies, petitions and other direct actions, and "
               "split outreach lists between the team",
    "description": """
Union Steward Suite - Direct Actions
=====================================

Lightweight tracking for organizing activity that isn't a grievance or a
Weingarten meeting - informational pickets, rallies, petition drives,
button days, know-your-rights trainings, outreach drives, and similar.

Outreach: give an action a list of people to reach and a team to reach
them. Split Between Team deals the list out evenly; each teammate works
their share from My Outreach. Email a contact from their row (or send the
action's intro email to all of yours at once) and their reply comes back to
the same row, which moves to Replied. Statuses: To Contact, Contacted,
Replied, Follow Up, On Board, Declined.
""",
    "author": "Tiesa",
    "license": "LGPL-3",
    "website": "https://github.com/LadyHwesta/union-steward-addons",
    "depends": ["union_base", "mail"],
    "data": [
        "security/ir.model.access.csv",
        "views/union_outreach_views.xml",
        "views/union_direct_action_views.xml",
        "views/union_menus.xml",
    ],
    "installable": True,
    "application": False,
}
