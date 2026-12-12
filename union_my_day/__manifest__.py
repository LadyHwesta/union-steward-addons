{
    "name": "Union Steward Suite - My Day",
    "version": "19.0.1.0.0",
    "category": "Productivity",
    "summary": "My Day for stewards: grievances, Weingarten meetings, direct actions, "
               "outreach, and a graph of the union's activity",
    "description": """
Union Steward Suite - My Day
============================
Adds a steward's day to My Day (the start screen):

* **Union activity** - a graph across the top: grievances opened and closed,
  Weingarten meetings and direct actions, week by week for the last 12
  weeks. The whole union's by default; each steward can switch it to only
  their own in My Day's preferences.
* **Grievances** - the open grievances you handle, nearest response deadline
  first, then new ones nobody is handling yet, with Take.
* **Weingarten meetings** - your coming meetings, then requests with no
  steward yet, with Take.
* **Direct actions** - coming actions you organize or are part of, then
  planned ones with no organizer, with Take.
* **Outreach** - your outreach contacts, replies first, then contacts nobody
  is assigned to, with Take.

The sections show for stewards only. Installs itself once My Day and the
suite's grievance, Weingarten and direct action modules are installed.
""",
    "author": "Meskis Works",
    "license": "LGPL-3",
    "website": "https://github.com/LadyHwesta/union-steward-addons",
    "depends": ["my_day", "union_grievance", "union_weingarten", "union_direct_action"],
    "auto_install": True,
    "installable": True,
}
