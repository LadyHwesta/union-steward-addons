from build_course_data import flow, note, p, path, shot, steps, tip, ul, warn

M = "union_elearning_setup"

COURSE = {
    "module": M, "xmlid": "channel_setup", "name": "Setting Up Your Local",
    "description": "For officers and administrators: enter your contract, facilities and units, build the grievance "
                   "procedures, add members and get your stewards working.",
    "groups": [],
    "sections": [
        ("Your contract", [
            ("The order to do things in", [
                p("Each piece builds on the one before, so this order saves going back:"),
                flow(("fa-file-text-o", "Contract"), ("fa-hospital-o", "Facility and units"),
                     ("fa-list-ol", "Procedures"), ("fa-users", "Members"), ("fa-star", "Stewards")),
                p("Have the contract open beside you. Grievance deadlines come from what you enter here, so a wrong "
                  "number becomes a wrong deadline for everyone."),
                note("Is it already there?", "Your contract may have been set up for you. Look in "
                     + path("Union", "Configuration", "Contracts") + " first, then check it against the real one."),
            ]),
            ("Contract, facility and units", [
                steps("Open " + path("Union", "Configuration", "Contracts") + " and click <strong>New</strong>. Enter "
                      "the name, the <strong>Employer</strong> (a company) and the dates it runs.",
                      "Fill in <strong>Steward Release Notice (hours)</strong> if the contract sets one. Meetings asked "
                      "for later than that are flagged. Enter 0 for no rule.",
                      "On <strong>Shifts and Differentials</strong>, copy in the shift times and extra pay. Stewards see "
                      "them on each member.",
                      "Open " + path("Union", "Configuration", "Facilities") + " and add the workplace.",
                      "On the facility's <strong>Bargaining Units</strong> tab, add each unit and choose its "
                      "<strong>Contract</strong>."),
                shot(M, "contract.png", "A contract with its employer, dates, 48 hours of steward release notice and two "
                     "bargaining units", "one contract, two units at the same hospital."),
                p("Then add the employer's people under " + path("Union", "HR and Management") + ", with who each one "
                  "<strong>Reports To</strong>. Choose the facility's <strong>Assigned HR Rep</strong>, and they'll be "
                  "listed on each new case there."),
            ]),
            ("Grievance procedures", [
                p("Most contracts have more than one procedure, usually one for contract questions and a faster one for "
                  "discipline. Enter each separately."),
                steps("Open " + path("Union", "Configuration", "Grievance Procedures") + " and click "
                      "<strong>New</strong>.",
                      "Name it, choose the <strong>Contract</strong>, and say whether the union or the employer files "
                      "it.",
                      "Add the steps in order. In <strong>Days to Act</strong>, enter how long you have to take "
                      "<em>that</em> step, counted from the incident or from the employer's last answer.",
                      "Choose <strong>Calendar days</strong> or <strong>Business days</strong>, as the contract "
                      "defines them.",
                      "In the notes, write what happens when either side misses a deadline."),
                shot(M, "procedure.png", "A grievance procedure with three steps, each with its days to act and a short "
                     "description of when they're counted from", "write what the days are counted from beside each step."),
                warn("Use 0 with care", "0 means the contract sets no limit. Stewards then get no deadline and no "
                     "reminder for that step. Say so in its description."),
                tip("Have someone check it", "Ask a second person to read every number back from the contract. Then make "
                    "a test grievance, check its deadline, and delete it."),
            ]),
        ]),
        ("Your people", [
            ("Members and dues", [
                p("Add members one at a time from " + path("Union", "Members") + ", or bring in a list from a "
                  "spreadsheet. On the <strong>Membership</strong> tab, choose the <strong>Facility</strong> first. If "
                  "it has only one unit, that's filled in."),
                p("To bring in a list, open Members, click the gear, then <strong>Import records</strong>. Useful "
                  "columns are name, email, phone, Facility, Bargaining Unit, Job Classification, Shift and Hire Date. "
                  "Try five rows first."),
                ul("Use personal email addresses. Work email may be read by the employer.",
                   "Never put Social Security numbers or health details in here."),
                p("If dues are taken from paychecks there's no invoice to pay, so click <strong>Mark Dues "
                  "Current</strong> on a member to record one year as paid. Do it again each year."),
                shot(M, "dues.png", "A member's Membership tab with the Mark Dues Current button",
                     "one click records a year of dues."),
            ]),
            ("Giving a steward access", [
                p("A steward needs three things: a login, the Steward right, and the steward tick on their own contact. "
                  "Miss one and they won't get reminders, or won't be able to take cases."),
                steps("Open " + path("Settings", "Users & Companies", "Users") + " and click <strong>New</strong>. Enter "
                      "their name and personal email address.",
                      "Under <strong>Union Steward Suite</strong>, choose <strong>Steward</strong>, and save. They're "
                      "sent an invitation to choose a password.",
                      "Find their contact in " + path("Union", "Members") + ". On the <strong>Membership</strong> tab, "
                      "tick <strong>Is a Union Steward</strong>, add the units they represent, and enter the date you "
                      "told the employer in writing."),
                warn("Already in your members list?", "A new login makes a <strong>second contact</strong> with the same "
                     "name. Combine them: in the Contacts app's list view, select both, then "
                     + path("Actions", "Merge") + ". Afterwards, open the one that's left, check its unit and steward "
                     "details, and click <strong>Mark Dues Current</strong> again if their dues were up to date."),
                shot(M, "stewards.png", "The Stewards list with each steward's facility, unit, shift and the date the "
                     "employer was told", "the Stewards list: check nobody's missing a unit or a date."),
                p("<strong>Extra rights</strong>, only for those who need them:"),
                ul("<strong>Contact: Creation</strong>, to add and change members.",
                   "<strong>Email Marketing</strong>, to email the membership."),
                warn("The Steward right opens every case", "It shows every grievance and Weingarten meeting, and lets "
                     "them change contracts and procedures. Give it only to stewards. People on the hardship fund's "
                     "committee get their own access, from " + path("Union", "Hardship Fund", "Committee") + "."),
            ]),
            ("When a steward steps down", [
                steps("Change the <strong>Handling Steward</strong> on their open grievances, and the steward on their "
                      "coming meetings.",
                      "Remove the Steward right from their login, or archive the login if they've left.",
                      "Untick <strong>Is a Union Steward</strong> on their contact.",
                      "Tell the employer in writing."),
                p("Do the first step the same day. Reminders keep going to them until you do."),
                tip("Training new stewards", "New stewards are enrolled in <em>Steward Essentials</em>, <em>Handling "
                    "Grievances</em> and <em>Organizing and Outreach</em> as soon as they get the Steward right, if "
                    "those courses are installed. The hardship fund's committee gets its own course. You "
                    "invite people to this one yourself."),
            ]),
        ]),
    ],
    "quiz": [
        ("A contract gives 14 days from the Step 1 answer to file at Step 2. Where does 14 go?",
         ["Days to Act on Step 1", "Days to Act on Step 2", "Steward Release Notice"], 1),
        ("You create a login for someone who's already in the members list. What next?",
         ["Merge their two contacts", "Nothing: Odoo links them by email", "Delete the member record"], 0),
        ("A step has 0 for Days to Act. What do stewards get?",
         ["A reminder the same day", "A warning on the grievance", "No deadline and no reminder"], 2),
        ("What can someone with the Steward right see?",
         ["Only their own cases", "Every grievance and Weingarten meeting",
          "Only cases in their own unit"], 1),
    ],
}
