# Union Steward Suite - Direct Actions

Lightweight tracking for organizing activity that isn't a grievance or a
Weingarten meeting: informational pickets, rallies, petition drives,
button days, know-your-rights trainings, press actions.

One model, `union.direct_action` - name, type, date, which unit(s) it
targeted, the organizing steward, participants, a plain planned/completed/
cancelled state, and notes. No deadline or procedural logic here (unlike
grievances) since direct actions aren't governed by the contract.

## Outreach

For any action that means reaching a list of people (organizers at other
workplaces, coworkers for a petition, a phone bank), the action's
**Outreach** tab holds:

- **Outreach Team**: the users sharing the work.
- **Outreach List** (`union.outreach`): one row per contact, with who it's
  assigned to, a status (To Contact, Contacted, Replied, Follow Up, On
  Board, Declined), the last contact date and notes. One row per contact
  per action.
- **The email**: a subject and message for the first contact.
  `{first_name}`, `{name}` and `{my_name}` are filled in per contact.

Contacts come from **Add Contacts** on the action, or from a selection in
Contacts (Actions > Add to Outreach List). **Split Between Team** gives each
unassigned contact to whoever has the fewest, so earlier assignments stay.

Each teammate works from **Union > My Outreach** (their own open rows, as a
list or a board by status). **Email** on a row opens the composer with the
message filled in; **Send Intro Email** on selected rows sends it to each of
your own contacts still To Contact. Either way the row moves to Contacted,
the email is in its chatter, and a reply comes back to the row, moves it to
Replied and notifies the assigned teammate (who follows their rows).
Activities on a row handle follow-up reminders.
