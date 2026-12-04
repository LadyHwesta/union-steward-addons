# -*- coding: utf-8 -*-
{
    "name": "Union Steward Suite - Member Mailing Lists",
    "version": "19.0.1.0.0",
    "category": "Association",
    "summary": "An All Members list and one list per bargaining unit, kept up to date "
               "as members join, move and leave",
    "description": """
Union Steward Suite - Member Mailing Lists
==========================================

Adds Email Marketing to the suite, for emails to the membership about
direct actions, meetings and news:

* **All Members**: everyone with a facility or bargaining unit and an email
  address is on it.
* **One list per bargaining unit**, made with the unit and named after its
  facility, e.g. "Valley Hospital: Nurses Unit".
* **Kept up to date**: adding a member subscribes them; moving them to
  another unit or facility moves their unit list too; archiving or removing
  them takes them off. Changing their name or email updates the list
  contact.
* **Unsubscribes are respected**: someone who unsubscribed from All Members
  stays unsubscribed, including from the list of a unit they move to.
  Employer HR and management contacts are never on these lists.
""",
    "author": "Tiesa",
    "license": "LGPL-3",
    "website": "https://github.com/LadyHwesta/union-steward-addons",
    "depends": ["union_base", "mass_mailing"],
    "data": [
        "data/mailing_list_data.xml",
        "views/union_mailing_views.xml",
    ],
    "post_init_hook": "post_init_hook",
    "installable": True,
}
