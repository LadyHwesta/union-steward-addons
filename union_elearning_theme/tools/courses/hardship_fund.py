from build_course_data import flow, note, p, path, shot, steps, tip, ul, warn

M = "union_elearning_hardship_fund"

COURSE = {
    "module": M, "xmlid": "channel_hardship_fund", "name": "Running the Hardship Fund",
    "description": "Take a member's request from first contact to payment, fairly and privately, with books that always "
                   "show what's left.",
    "groups": [],
    "sections": [
        ("Requests", [
            ("Taking a request", [
                p("Someone asking for help is often having one of the worst weeks of their life. Quick, kind and private "
                  "matters as much as accurate."),
                steps("Open " + path("Union", "Hardship Fund") + " and click <strong>New</strong>.",
                      "Choose the <strong>Member</strong> and enter the <strong>Amount Requested</strong>.",
                      "Write the reason in a sentence or two: enough to decide on, and no more.",
                      "Add the <strong>Reviewing Steward(s)</strong>. Two people is safer than one.",
                      "Click <strong>Start Review</strong> once someone is looking at it."),
                shot(M, "request.png", "A hardship request under review, with the fund's current balance at the top, the "
                     "amount requested and the reviewing stewards", "the fund's balance is right there while you decide."),
                warn("Who can see this", "Every steward can open hardship requests, not only the reviewers. Leave out "
                     "diagnoses and family details. If you had to see a document, note that you saw it instead of "
                     "attaching it."),
            ]),
            ("Deciding", [
                p("Use the rules your union has written down, the same way for everyone. If there aren't any yet, agree "
                  "them before the next request: who qualifies, the most you'll give, and how often."),
                ul("Check <strong>Current Fund Balance</strong> at the top of the request.",
                   "To give less than was asked, type the <strong>Amount Approved</strong> first. Left empty, the full "
                   "amount is used.",
                   "Click <strong>Approve</strong> or <strong>Deny</strong>. If you deny it, fill in the "
                   "<strong>Denial Reason</strong>."),
                warn("The balance won't stop you", "You can approve and pay more than the fund holds, and approved "
                     "requests that aren't paid yet aren't taken off the balance. Add those up yourself first."),
                note("Requests from a friend, a relative or yourself", "Hand them to another steward. The system doesn't "
                     "stop you from approving your own request, so your union's rules have to."),
                p("Then tell the member yourself. If the answer is no, say why and mention any other help you know of."),
            ]),
        ]),
        ("The money", [
            ("Paying a request", [
                flow(("fa-inbox", "Submitted"), ("fa-search", "Under Review"), ("fa-check", "Approved"),
                     ("fa-money", "Paid")),
                p("<strong>Mark Paid records the payment in your books. It doesn't send any money.</strong> So:"),
                steps("Pay the member the way your union does: a check or a transfer.",
                      "Open the approved request and click <strong>Mark Paid</strong>.",
                      "The <strong>Disbursement Entry</strong> appears, and the fund's balance goes down."),
                shot(M, "paid.png", "A paid request showing the amount approved, the disbursement entry and the fund's "
                     "lower balance", "paid, with its entry in the books."),
                note("Not allowed?", "Approving is open to any steward, but Mark Paid needs accounting rights too. Having "
                     "one person approve and your treasurer pay is good practice anyway."),
                p("The entry is dated the day you click, so do it the day you pay."),
            ]),
            ("Money coming in", [
                p("The fund is a tag in your accounts called <em>Hardship Fund</em>. Anything with that tag counts "
                  "towards the balance. To record a contribution:"),
                steps("In Accounting (it may be called Invoicing), open <strong>Journal Entries</strong> and click "
                      "<strong>New</strong>.",
                      "Add a line for the account the money went into, as a debit.",
                      "Add a line for the income account, as a credit, and set its <strong>Analytic "
                      "Distribution</strong> to <strong>Hardship Fund, 100%</strong>.",
                      "Click <strong>Post</strong>, then open any request and check that the balance went up."),
                warn("Tag only the income line", "If both lines have the tag they cancel out, and the balance doesn't "
                     "change."),
                p("If money arrives as a bank statement line, use the same tag when you match it to the income account."),
            ]),
            ("First-time setup", [
                p("Mark Paid won't work until two accounts are chosen. It takes an administrator, once:"),
                steps("Open <strong>Settings</strong> and find <strong>Hardship Fund</strong>.",
                      "<strong>Hardship Fund Disbursement Account</strong>: the expense account for money given out.",
                      "<strong>Hardship Fund Payable/Cash Account</strong>: where the payment comes from.",
                      "Click <strong>Save</strong>."),
                shot(M, "settings.png", "The Hardship Fund settings with a disbursement account and a payable or cash "
                     "account chosen", "ask your treasurer which two accounts to use."),
                warn("If you import bank statements", "Choose <strong>Outstanding Payments</strong> for the second one, "
                     "not the bank account. The payment is then matched when the statement comes in. With the bank "
                     "account itself, it would be counted twice."),
                tip("Try it", "Follow one small real request all the way through, and check the balance before and "
                    "after."),
            ]),
        ]),
    ],
    "quiz": [
        ("What does Mark Paid do?",
         ["Sends the member the money", "Records the payment in the books", "Emails the member"], 1),
        ("The fund has $1,000. You approve $800, then another request for $500. What happens?",
         ["Odoo refuses the second one", "Odoo changes it to $200",
          "Odoo lets you: you have to add up the approved requests yourself"], 2),
        ("Which line of a contribution gets the Hardship Fund tag?",
         ["Only the income line", "Only the bank line", "Both lines"], 0),
        ("Who can open a hardship request?",
         ["Only the reviewing stewards", "Every steward", "Every member"], 1),
    ],
}
