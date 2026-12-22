# Union Steward Suite

Odoo 19 **Community** modules for any union local: members, stewards,
contracts and bargaining units, Weingarten meetings, grievances, direct
actions, and a hardship fund. A contract's own terms (units, shift
differentials, grievance procedures and deadlines, steward notice) are data
you set up per contract, or install as a contract pack.

## Modules

- [`union_base/`](union_base/) - **facilities** with their bargaining
  units, each unit with its own **contract** (employer, dates, shift and
  differential terms); members (via vendored OCA `membership`'s own
  "Members" menu, distinct from core Customers - see `VENDORED.md`) with
  their facility and unit; stewards (a flag, which unit(s) they represent,
  when the employer was told); and the employer's **HR and management**
  people with who reports to whom, as contacts only: never a login, never
  a follower, never filled in as a recipient.
- [`union_weingarten/`](union_weingarten/) - investigatory-interview /
  Weingarten-rights meetings: who's being interviewed, which steward(s)
  represent them, and a flag when the steward's release was requested
  later than the contract's required notice. Installable standalone.
- [`union_grievance/`](union_grievance/) - grievances that follow each
  contract's own procedures: ordered steps with deadlines in calendar or
  business days, Next Step to move on, employer-filed grievances, and an
  Odoo activity reminder on the handling steward for every deadline.
  Optionally links back to Weingarten meetings.
- [`union_direct_action/`](union_direct_action/) - lightweight tracking for
  informational pickets, rallies, petitions, button days, and similar
  organizing activity.
- [`union_hardship_fund/`](union_hardship_fund/) - a member hardship fund with
  its own committee: votes, recusal, case records, limits, and real books,
  run by the union or by a separate organization (501(c)(3) or not).
- [`union_mailing/`](union_mailing/) - Email Marketing for the membership:
  an All Members list and one list per bargaining unit, kept up to date as
  members join, move between units or facilities, and leave.
- [`union_my_day/`](union_my_day/) - a steward's day on My Day (the start
  screen, `my_day` in [odoo-addons](https://github.com/LadyHwesta/odoo-addons)):
  a graph of the union's activity across the top, and their grievances,
  Weingarten meetings, direct actions and outreach, each followed by new
  ones nobody has taken yet. Installs itself with My Day.

Documents and in-browser editing (ONLYOFFICE) work with the suite through
the separate `dms_onlyoffice` module in
[odoo-addons](https://github.com/LadyHwesta/odoo-addons), which needs an
ONLYOFFICE Docs server.

### Courses

eLearning courses that teach the suite, each its own module:

- [`union_elearning_steward/`](union_elearning_steward/) - Steward Essentials:
  My Day, members and contracts, HR and management, Weingarten meetings.
- [`union_elearning_grievance/`](union_elearning_grievance/) - Handling
  Grievances: filing, getting deadlines right, and closing.
- [`union_elearning_organizing/`](union_elearning_organizing/) - Organizing
  and Outreach: direct actions, shared outreach lists, member emails.
- [`union_elearning_hardship_fund/`](union_elearning_hardship_fund/) - Running
  the Hardship Fund, for its committee: votes, recusal, payments, settings.
- [`union_elearning_setup/`](union_elearning_setup/) - Setting Up Your Local,
  for officers: contracts, procedures, members and stewards.

Stewards are enrolled in the first three, and the fund's committee in the
hardship fund one. The setup course is by invitation.
[`union_elearning_theme/`](union_elearning_theme/) holds their shared look
and the tools that build the lessons and take the screenshots.

### Contract packs

A contract pack is a small data-only module that installs one real
contract: its facility and bargaining units, shift differentials, steward
release notice and grievance procedures. It depends on `union_grievance`
and holds nothing but XML data, so a union can keep its own pack private
or publish it.

## Testing

See [`testing/`](testing/) for a self-contained local Odoo 19 + Postgres
instance to try these modules against.

## Vendored code

See [`VENDORED.md`](VENDORED.md).
