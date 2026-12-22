# Union Steward Suite - Hardship Fund

A union's member hardship fund, run the way that union chooses. Everything
below is a setting on the fund (**Union > Hardship Fund > Fund Settings**),
not a requirement.

## Who runs it

- **The union itself**: the fund is part of the union's own books.
- **A separate organization**: create a company for it in Odoo (its own bank
  account and chart of accounts) and choose it under *Books*. The balance only
  counts that company's entries, and payments post there. Committee members
  don't need access to the company.
- **501(c)(3)** turns on the complete case record: address, amount, purpose,
  how the need was checked, why they were chosen, and any relationship to the
  fund's people (Rev. Rul. 56-304). It isn't legal advice, and doesn't make a
  fund a charity.

Donations, donor receipts and charity reports come from
[nonprofit-addons](https://github.com/LadyHwesta/nonprofit-addons), installed
alongside if the union wants them.

## The committee

**Union > Hardship Fund > Committee**: each member has a role, a term and the
date they signed the confidentiality and conflict of interest agreement.
**Give Access** (administrators) adds the *Committee* right to their login, or
makes a login on the same contact. It opens hardship requests only, never
grievances, Weingarten meetings or direct actions. When the term ends or the
member is archived, the right is removed, and a login made just for the
committee is archived.

Rights: *Committee*, and *Fund Manager* (the committee list and settings).
Stewards can enter a request and see its status, not other people's requests
or the committee's discussion.

## A request

Submitted, Under Review, Approved or Denied, Paid; or Withdrawn. The status
only moves by the buttons.

- **What happens next**: a box at the top of each request says whether voting
  is open, who still has to vote, and which members aren't ready to and why.
- **Votes**: the fund's number of matching votes decides. Each voter confirms
  they have no conflict of interest. Changing the amount restarts the vote.
- **Recusal**: by the member, by a fund manager, or by itself for someone's own
  request (and, if chosen, for their own facility). A record rule then hides
  the request, its votes and its messages from them, whatever other rights
  they have.
- **Limits**: per request, per person in 12 months, and what the fund has left
  after approved requests.
- **Payment**: by the treasurer, or a committee member with accounting rights,
  who didn't vote. It posts a journal entry and sends no money.
- **Case Record**: a PDF with the votes and recusals, from the Print menu.

Decided requests can't be changed or deleted.

## Contributions

Entered in Accounting as journal entries or matched bank lines, with the
income line tagged **100%** to the *Hardship Fund* analytic account.
