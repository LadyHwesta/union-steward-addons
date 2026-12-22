# Union Steward Suite: Hardship Fund Contributions

One-time, monthly, quarterly and annual contributions to the hardship fund, on the union's
website and separate from payroll. Installing it is optional: the fund works
without it.

## Setting it up

1. **A payment provider** (Accounting > Configuration > Payment Providers), in
   the company that keeps the fund's books. For Stripe, use an account in the
   fund's own organization's name. Turn on **Allow Saving Payment Methods**, or
   recurring contributions can't be offered. Keep it in **Test Mode** until launch.
2. **Union > Hardship Fund > Fund Settings > Online Contributions**: choose the
   **Contributions Account**, **Time Zone** (it dates the receipts), suggested
   amounts and the smallest contribution.
   Fund managers can open the page now; nobody else can.
3. Try it with the provider's test card.
4. When the organization is allowed to ask for money, take the provider out of
   test mode and turn on **Take Contributions Online**.
5. Turn on **Contributions Are Tax-Deductible** only once the IRS has recognized
   the organization. It changes the page and the receipts.

## Making the page yours

Open the page on the website and choose **Edit**. The title, introduction, small
print and thank-you text can be typed over, and building blocks (a picture, your
mission, a story) can go above and below the form. The same texts are in Fund
Settings under **Words on the Page**; the thank-you text is also in the receipt.
Someone who edits the website but isn't a fund manager can add building blocks,
but not change those texts.

The form itself, and the sentence about tax, can't be edited: the first keeps
getting updates, and the second follows the fund's settings. Emails are under
Settings > Technical > Email Templates.

## Going live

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
- **Recurring**: a daily job charges the saved card. The date moves on before the
  card is charged, so a breakdown can miss a payment but can't charge twice, and
  missed ones aren't caught up. A declined card is tried again after 3 days,
  and put on hold after the third failure. The contributor is emailed each time.
- A yearly payment is announced by email three weeks ahead.
- A new card is saved without taking a payment, and the dates stay the same. If
  payments were on hold, the missed one is taken the next time the daily job runs.
- Contributors change the amount, use a different card or stop from the link in
  any receipt. The link is a secret: whoever has it can do those things, but
  can't see card or contact details.
- Only fund managers see contributions and who gave. Committee members see the
  balance.
