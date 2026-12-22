from build_course_data import flow, note, p, path, shot, steps, table, tip, ul, warn

M = "union_elearning_hardship_fund"

COURSE = {
    "module": M, "xmlid": "channel_hardship_fund", "name": "Running the Hardship Fund",
    "description": "For the fund's committee: take a request from first contact to payment, fairly and privately, with a "
                   "record that stands up and books that always show what's left.",
    "groups": ["union_hardship_fund.group_hardship_committee"],
    "sections": [
        ("Requests", [
            ("Who does what", [
                p("The fund has its own committee. Being on it opens hardship requests, and nothing else in the union's "
                  "files."),
                flow(("fa-inbox", "Submitted"), ("fa-search", "Under Review"), ("fa-check", "Approved"),
                     ("fa-money", "Paid")),
                table(("Who", "What they do"),
                      ("Any steward", "Enters a request for a member, and hears the outcome. They can't see other "
                       "requests, or the committee's discussion."),
                      ("Chair, reviewers and secretary", "Review requests and vote."),
                      ("Treasurer", "Pays approved requests and records it. Has no vote unless your union gives them "
                       "one.")),
                p("Two matching votes decide a request, unless your fund is set up differently."),
                warn("Keep it in the committee", "Someone asking for help is often having one of the worst weeks of "
                     "their life. Don't discuss a request outside the committee, even with another steward."),
            ]),
            ("Entering a request", [
                steps("Open " + path("Union", "Hardship Fund", "Requests") + " and click <strong>New</strong>.",
                      "Choose the <strong>Member</strong>, and the <strong>Purpose</strong> it's for.",
                      "Enter the <strong>Amount Requested</strong>.",
                      "Write the <strong>Reason</strong> in a sentence or two: enough to decide on, and no more."),
                p("The chair gets a to-do to start the review."),
                warn("No diagnoses", "Write <em>unpaid medical leave</em>, not the illness. If you had to see a private "
                     "document, note that you saw it instead of attaching it."),
            ]),
        ]),
        ("Deciding", [
            ("Reviewing, and the case record", [
                p("Click <strong>Start Review</strong>. Everyone who can vote gets a to-do. From here on, the steward who "
                  "entered the request can see its status but not the discussion."),
                shot(M, "request.png", "A hardship request under review, with buttons to vote, recuse and withdraw, and "
                     "the amount the fund has available", "what's available already leaves out approved requests that "
                     "aren't paid yet."),
                p("Fill in the <strong>Case Record</strong> tab as you go:"),
                ul("<strong>How the Need Was Checked</strong>: what you saw or confirmed.",
                   "<strong>Why They Were Chosen</strong>: which of your written criteria they meet.",
                   "<strong>Relationship to the Fund's People</strong>: whether the member is related to anyone who "
                   "runs or pays for the fund."),
                shot(M, "case.png", "The Case Record tab with how the need was checked, why the member was chosen and "
                     "their relationship to the fund's people", "write it so someone could understand it in three "
                     "years."),
                note("Why it matters", "The IRS expects a charity to be able to show who it helped, how much, why, how "
                     "they were chosen, and any relationship to the people behind it. If your fund is a charity, a "
                     "request can't be approved until this is complete."),
                p("To give a different amount, change <strong>Amount to Approve</strong>. If anyone has voted, everyone "
                  "votes again on the new amount."),
            ]),
            ("Voting", [
                p("Voting opens when someone on the committee clicks <strong>Start Review</strong>. Until then there are "
                  "no vote buttons. The box at the top of a request says what happens next, and who still has to vote."),
                steps("Open the request from your to-do, or from " + path("Union", "Hardship Fund", "Requests") + ".",
                      "Read the request and the case record.",
                      "Discuss it with <strong>Log note</strong>. Never use Send message for this: it can go outside "
                      "the committee.",
                      "Click <strong>Vote to Approve</strong> or <strong>Vote to Deny</strong>.",
                      "Tick that you have no conflict of interest, add your reasons, and click <strong>Vote</strong>."),
                shot(M, "vote.png", "The voting window with the amount, the decision, a comment and a box to confirm "
                     "there's no conflict of interest", "your vote is kept with the case."),
                p("The request is decided as soon as there are enough matching votes. You can change your vote until "
                  "then by voting again."),
                note("No vote buttons?", "Either the review hasn't started, or your seat has no vote. If the box says "
                     "someone isn't ready, open them in the Committee list: they need an <strong>Agreement "
                     "Signed</strong> date, and an administrator has to click <strong>Give Access</strong>."),
                ul("The limits in the fund's settings are checked for you: the most per request, the most per person in "
                   "12 months, and what the fund has left.",
                   "The steward who entered the request is told the outcome, not the reasons.",
                   "Tell the member personally. If the answer is no, say why and mention any other help you know of."),
            ]),
            ("When to recuse yourself", [
                p("Recuse yourself if you're related to the member, close to them, or could gain from the decision. That "
                  "means staying out of the <strong>discussion</strong> as well as the vote."),
                steps("Click <strong>Recuse</strong> on the request.",
                      "Choose the reason and click <strong>Recuse</strong>."),
                p("The request then disappears from your list. You can't open it, see its messages or vote on it. The "
                  "case record shows that you were recused, and why."),
                ul("Your own request is recused for you when its review starts.",
                   "Your fund may also do this for requests from your own facility.",
                   "If someone should have recused themselves and hasn't, a fund manager can do it for them."),
                warn("It can't be undone", "If you aren't sure, ask the chair before you read any further."),
            ]),
        ]),
        ("The money", [
            ("Paying a request", [
                p("<strong>Mark Paid records the payment in the books. It doesn't send any money.</strong> So, if you're "
                  "the treasurer:"),
                steps("Pay the member the way your fund does: a check or a transfer.",
                      "On the <strong>Payment</strong> tab, enter the <strong>Check or Transfer Number</strong>.",
                      "Click <strong>Mark Paid</strong>. The payment is added to the books, and the balance goes down."),
                shot(M, "paid.png", "A paid request with its Payment tab showing the check number, date and who recorded "
                     "it", "paid, and in the books."),
                note("You voted on this request?", "Then someone else has to record the payment, unless your fund's "
                     "settings allow it. Two people for every payment protects the fund, and you."),
                tip("For the file", "Click the gear, then <strong>Print</strong>, then <strong>Case Record</strong> for "
                    "a PDF with the votes and recusals on it."),
            ]),
            ("Money coming in", [
                p("The fund is a tag in the accounts called <em>Hardship Fund</em>. Anything with that tag, in the "
                  "fund's own books, counts towards the balance. To record a contribution:"),
                steps("In Accounting (it may be called Invoicing), open <strong>Journal Entries</strong> and click "
                      "<strong>New</strong>.",
                      "Add a line for the account the money went into, as a debit.",
                      "Add a line for the income account, as a credit, and set its <strong>Analytic "
                      "Distribution</strong> to <strong>Hardship Fund, 100%</strong>.",
                      "Click <strong>Post</strong>, then check that the balance went up in "
                      + path("Union", "Hardship Fund", "Fund Settings") + "."),
                warn("Tag only the income line", "If both lines have the tag they cancel out, and the balance doesn't "
                     "change."),
                p("If money arrives as a bank statement line, use the same tag when you match it to the income account."),
            ]),
            ("Taking contributions online", [
                p("The fund can have its own page on your website, where anyone can give by card: once, monthly, "
                  "quarterly or annually. It's separate from payroll, and the employer isn't told who gives."),
                note("Is it installed?", "This is an optional app, <strong>Hardship Fund Contributions</strong>. If fund "
                     "managers don't see " + path("Union", "Hardship Fund", "Contributions") + ", ask your "
                     "administrator about it. The rest of this lesson is for fund managers."),
                shot(M, "contribute.png", "The contribution page, with a choice of once, monthly, quarterly or annually, "
                     "suggested amounts, and boxes for a name and email", "what a contributor sees."),
                p("<strong>Before you open it</strong>"),
                warn("Check that you're allowed to ask", "Many states require a charity to register before it asks for "
                     "money. Wait until the fund's filings are through, and ask your attorney if you aren't sure."),
                steps("Have your administrator connect a <strong>payment provider</strong>, such as Stripe, in the "
                      "fund's own name. It has to allow saving cards, or people can only give once.",
                      "In " + path("Union", "Hardship Fund", "Fund Settings") + ", under <strong>Online "
                      "Contributions</strong>, choose the <strong>Contributions Account</strong> and <strong>Time "
                      "Zone</strong>. You need accounting rights to see the account.",
                      "Under <strong>Words on the Page</strong>, make the title, introduction and thank-you text your "
                      "own. You can also open the page on the website and click <strong>Edit</strong>.",
                      "Open the <strong>Page Address</strong> and try it with a test card. Until you open it to "
                      "everyone, only fund managers can see the page.",
                      "Have your administrator take the payment provider out of test mode. Then turn on <strong>Take "
                      "Contributions Online</strong>."),
                warn("Tax-deductible?", "Turn on <strong>Contributions Are Tax-Deductible</strong> only once the IRS has "
                     "recognized the fund as a 501(c)(3). It changes what the page and every receipt say."),
                p("<strong>Once it's open</strong>"),
                shot(M, "contributions.png", "The Contributions list with each contribution's number, date, contributor, "
                     "frequency and amount", "only fund managers see who gave. The rest of the committee sees the "
                     "balance."),
                ul("Each contribution is added to the books and the balance for you, and a receipt is emailed. "
                   "<strong>Don't enter it again</strong> in Journal Entries.",
                   "The balance goes up by the full amount given. The provider's fees are recorded when you match its "
                   "payout to your bank.",
                   "To refund a contribution, have whoever does the fund's books refund the payment in Accounting. The "
                   "balance goes down by itself."),
                p("<strong>Monthly, quarterly and annual contributions</strong>"),
                p("Their cards are charged automatically. You'll find them in "
                  + path("Union", "Hardship Fund", "Recurring Contributions") + "."),
                table(("What happens", "What to do"),
                      ("Someone wants to change the amount, use a different card or stop",
                       "Point them to the link in any of their receipts. They don't need a login."),
                      ("They can't find a receipt, and want to stop",
                       "Open their recurring contribution and click <strong>Stop</strong>. They're told by email, and "
                       "only they can start again."),
                      ("A card is declined",
                       "Nothing yet. It's tried again after three days, and they're emailed each time. After the third "
                       "time, payments go on hold until they use a different card."),
                      ("An annual payment is coming up", "Nothing. They're emailed three weeks before.")),
                warn("Treat the link like a key", "Anyone with the link in a receipt can change or stop that "
                     "contribution. Don't forward someone's receipt."),
                tip("Need to pause everything?", "Turn off <strong>Take Contributions Online</strong>. The page closes, "
                    "and no cards are charged. When you turn it back on, anyone whose payment came due in the meantime is "
                    "charged once, not once for each payment missed."),
            ]),
        ]),
        ("Setting it up", [
            ("The fund's settings", [
                p("Every union runs its fund its own way. A fund manager sets yours in "
                  + path("Union", "Hardship Fund", "Fund Settings") + "."),
                shot(M, "settings.png", "Fund Settings with who runs the fund, how decisions are made, the limits and "
                     "the accounts", "match these to your by-laws."),
                ul("<strong>Run By</strong>: the union itself, or a separate organization. A separate one needs its own "
                   "company in Odoo, so its money and books stay apart.",
                   "<strong>501(c)(3) Charity</strong>: only if it is one. It turns on the complete case record.",
                   "<strong>Decisions</strong>: how many votes, whether a voter can also pay, and who's recused.",
                   "<strong>Limits</strong>: 0 means no limit.",
                   "<strong>Assistance Account</strong> and <strong>Paid From</strong>: Mark Paid won't work until both "
                   "are chosen. You need accounting rights to see them."),
                note("A small committee?", "Normally the treasurer pays and doesn't vote. If you don't have enough "
                     "people for that, tick <strong>Can Vote</strong> on the treasurer's seat, set <strong>Votes "
                     "Needed</strong> to 1, or untick <strong>Payer Can't Have Voted</strong>. Change only what you "
                     "have to: a second person checking each payment protects everyone."),
                warn("If you import bank statements", "Choose <strong>Outstanding Payments</strong> for Paid From, not "
                     "the bank account. The payment is then matched when the statement comes in. With the bank account "
                     "itself, it would be counted twice."),
            ]),
            ("Building the committee", [
                p("This works the same for a steward from another facility, or for someone who's never used this "
                  "system."),
                steps("Open " + path("Union", "Hardship Fund", "Committee") + " and click <strong>New</strong>.",
                      "Choose the person, or type their name to add them. Enter their email address and "
                      "<strong>Facility</strong>.",
                      "Choose their <strong>Role</strong> and when their term starts and ends.",
                      "Have them sign your confidentiality and conflict of interest agreement. Enter the date in "
                      "<strong>Agreement Signed</strong>, and attach the signed copy.",
                      "Click <strong>Give Access</strong>. If they have no login, they're emailed an invitation to "
                      "choose a password."),
                shot(M, "committee.png", "The Committee list with each member's role, facility, term, agreement date and "
                     "whether they can open requests", "who's on the committee, from where, and until when."),
                note("No Give Access button?", "Only an administrator can create logins. Ask them to open this page."),
                warn("Don't give them the Steward right", "It would open your facility's grievances and Weingarten "
                     "meetings to them. Give Access is all they need."),
                p("When a term ends, their access ends the next day by itself. If someone leaves early, archive them in "
                  "the Committee list. A login made only for the committee is closed at the same time."),
            ]),
        ]),
    ],
    "quiz": [
        ("What does Mark Paid do?",
         ["Sends the member the money", "Records the payment in the books", "Emails the member"], 1),
        ("Your cousin asks the fund for help. What do you do?",
         ["Join the discussion but don't vote", "Vote, and mention it in your comment",
          "Click Recuse, and stay out of the discussion and the vote"], 2),
        ("Someone from another hospital joins the committee. What access do they get?",
         ["Give Access, from the Committee list", "The Steward right", "An administrator login"], 0),
        ("One person has voted, and you change the amount to approve. What happens?",
         ["Their vote counts for the new amount", "Everyone votes again", "The request is denied"], 1),
        ("Which line of a contribution gets the Hardship Fund tag?",
         ["Only the income line", "Only the bank line", "Both lines"], 0),
        ("Someone gives $25 on the fund's web page. What do you enter in the books?",
         ["A journal entry with the Hardship Fund tag", "Nothing: it's recorded for you",
          "Only the card fee"], 1),
    ],
}
