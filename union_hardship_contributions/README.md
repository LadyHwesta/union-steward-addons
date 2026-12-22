# Union Steward Suite: Hardship Fund Contributions

One-time and monthly contributions to the hardship fund, on the union's
website and separate from payroll. Installing it is optional: the fund works
without it.

## Setting it up

1. **A payment provider** (Accounting > Configuration > Payment Providers), in
   the company that keeps the fund's books. For Stripe, use an account in the
   fund's own organization's name. Turn on **Allow Saving Payment Methods**, or
   monthly contributions can't be offered. Keep it in **Test Mode** until launch.
2. **Union > Hardship Fund > Fund Settings > Online Contributions**: choose the
   **Contributions Account**, **Time Zone** (it dates the receipts), suggested
   amounts and the smallest contribution.
   Fund managers can open the page now; nobody else can.
3. Try it with the provider's test card.
4. When the organization is allowed to ask for money, take the provider out of
   test mode and turn on **Take Contributions Online**.
5. Turn on **Contributions Are Tax-Deductible** only once the IRS has recognized
   the organization. It changes the page and the receipts.

The provider's **webhook** has to be set up on the live site: it's how a
payment is recorded when someone closes the page early, and how bank payments
that take days are finished.

## How it works

- A payment debits the bank side and credits the contributor, as any online
  payment does. A second entry moves it to the contributions account with the
  fund's tag. The fund's balance is therefore the full amount given; the
  provider's fees are booked when its payout is matched, and count against the
  fund only if that line has the fund's tag too.
- Refunds made from the payment in Accounting reverse the income.
- **Monthly**: a daily job charges the saved card. The date moves on before the
  card is charged, so a breakdown can miss a month but can't charge twice, and
  missed months aren't caught up. A declined card is tried again after 3 days,
  and put on hold after the third failure. The contributor is emailed each time.
- Contributors change the amount, use a different card or stop from the link in
  any receipt. The link is a secret: whoever has it can do those things, but
  can't see card or contact details.
- Only fund managers see contributions and who gave. Committee members see the
  balance.
