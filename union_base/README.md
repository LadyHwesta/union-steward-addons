# Union Steward Suite - Base

Members, stewards, contracts, bargaining units, and shift on top of
`res.partner`. Everything else in this suite depends on this module.
Nothing here is specific to one union: a contract pack (a small data-only
module) adds a real contract's details as data.

## Contracts

`union.contract` - one per collective bargaining agreement (Union >
Configuration > Contracts): the employer, effective and expiry dates, its
bargaining units, and its shift and differential terms. Other modules add
to it: `union_grievance` its grievance procedures, `union_weingarten` the
steward release notice.

## Members

Depends on OCA's `membership` module (vendored - see this repo's own
`VENDORED.md`) for its "Members" menu, a real action distinct from core
Customers rather than a rename of it (same pattern as this ecosystem's
amateur radio club suite).

**Union dues usually come by payroll check-off, never invoiced through
Odoo** - so `membership`'s own invoice-driven renewal workflow doesn't
apply. Use the **Mark Dues Current** button on a member's form instead: it
creates (or refreshes) one year of a `paid` membership line directly, with
no invoice attached. `membership_state` still reflects it correctly
(`paid`) since `membership`'s own compute preserves an explicitly-set state
when there's no invoice to derive it from.

## Facilities and bargaining units

`union.facility` (Union > Configuration > Facilities) - a workplace, such
as a hospital, with its employer, address, bargaining units, assigned HR
rep and the HR and management people who cover it.

`union.unit` - each belongs to a facility and has its own contract. A
facility usually has one unit, but can have several: a hospital where the
nurses have one contract and everyone else another has two units.

On a member, pick the **Facility** first: if it has only one unit, the unit
is filled in; otherwise choose it from that facility's units. Picking a unit
sets its facility, and moving someone to another facility drops a unit
that belonged to the old one (the same happens for imports). A member's
unit shows their contract on their form.

## HR and management

Union > HR and Management lists the employer's people as contacts, with
their title, HR or Management, the facilities they cover and who they
report to. The **Hierarchy** view shows the chain of command, so stewards
can tell who they're dealing with; each contact also shows their chain
("reports to ... › ...").

They are never insiders:

- **No login**: a user can't be created for one (portal invites included),
  and someone with a login can't be marked as one.
- **Never followers**: Add Followers refuses them, and anything that adds
  followers automatically leaves them out, so a steward's "Send message"
  can't reach them by accident.
- **Never filled in as recipients**: Odoo 19 puts suggested recipients,
  including whoever wrote last, into "To" by default. Employer contacts are
  left out, so writing to them is deliberate: type them into "To". Replying
  to one of their own emails (Reply on that message) still offers them.
- Their email replies still land on the grievance or meeting.

Grievances and Weingarten meetings (with those modules) have a facility,
taken from the member, and an **HR and Management** list that starts with
the facility's assigned HR rep.

## Shift

A plain `day`/`evening`/`night` field on every partner; when the member's
contract has shift and differential terms, they show right below it.

## Stewards

A boolean flag, which unit(s) they're designated to represent
(`steward_unit_ids`), and when the employer was told in writing
(`steward_designated_date`) - most contracts require that notice. A
dedicated **Stewards** menu (gated to the `group_union_steward` group)
lists just these partners.

## Security

One group, `group_union_steward`: full read/write on contracts, units and
(once the other modules in this suite are installed) every grievance/
Weingarten/hardship-fund model. Every other internal user gets read-only
access to contracts and units and none at all to the sensitive models -
grant `group_union_steward` only to actual stewards.
