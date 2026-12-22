from build_course_data import flow, note, p, path, shot, steps, table, tip, ul, warn

M = "union_elearning_grievance"

COURSE = {
    "module": M, "xmlid": "channel_grievance", "name": "Handling Grievances",
    "description": "Open a grievance, keep its deadline right at every step, and close it with a record the next "
                   "steward can rely on.",
    "groups": ["union_base.group_union_steward"],
    "sections": [
        ("Opening a grievance", [
            ("Before you file", [
                p("A grievance is a formal complaint that the employer broke the contract, or another rule your contract "
                  "lets you grieve. Get the facts first, and look up the deadline right away: some are only a few "
                  "days."),
                ul("<strong>Who</strong> was involved, and who saw it?",
                   "<strong>What</strong> happened, and <strong>when</strong> and <strong>where</strong>?",
                   "<strong>Which article</strong> of the contract does it break?",
                   "<strong>What would put it right?</strong>"),
                p("You can usually ask the employer for information you need to look into it, such as schedules, "
                  "policies or discipline records. Ask in writing, and keep a copy on the grievance."),
                tip("Every member, the same way", "A union has a legal duty to represent everyone in the unit fairly. "
                    "Good records of what you checked, and why you did or didn't go ahead, protect the member and "
                    "you."),
            ]),
            ("Filling in the form", [
                steps("Open " + path("Union", "Grievances") + " and click <strong>New</strong>.",
                      "Choose the <strong>Grievant</strong>. Their facility, unit and contract are filled in.",
                      "Choose yourself as <strong>Handling Steward</strong>. The deadline reminder goes to this "
                      "person.",
                      "Choose the <strong>Procedure</strong>. Contracts often have more than one, and discipline "
                      "usually has much shorter deadlines. The first <strong>Step</strong> is chosen for you.",
                      "Enter the <strong>Incident Date</strong> and the <strong>Contract Article/Section</strong>.",
                      "<strong>Set Date of Current Step to the incident date</strong>, then check the "
                      "<strong>Response Deadline Date</strong> against the contract. The next lesson explains why.",
                      "On the <strong>Description</strong> tab, write the statement: the facts, what was violated, and "
                      "the remedy you want."),
                shot(M, "grievance.png", "A grievance form with the grievant, procedure, contract article, dates, "
                     "deadline and a short written statement", "a grievance ready to file."),
                tip("Writing the statement", "Keep it short and factual, and save the arguments for the meeting. "
                    "<em>On or about</em> before a date, and <em>including but not limited to</em> before an article, "
                    "leave room to correct a detail later."),
                note("Is it filed yet?", "Saving it here is the union's own record. It doesn't send anything to the "
                     "employer. File it with them the way your contract says, and attach a copy here."),
            ]),
        ]),
        ("Deadlines", [
            ("Getting the deadline right", [
                p("Miss a deadline and, under many contracts, the grievance is lost however strong it was. This is the "
                  "most important lesson in the course."),
                p("Each step has a number of days to act. Odoo counts them from <strong>Date of Current Step</strong>. "
                  "So that box must hold <strong>the day the clock started</strong>:"),
                ul("for the first step, the day of the incident or discipline;",
                   "for later steps, the day the employer's answer arrived."),
                warn("Odoo fills in today", "On a new grievance, and each time you click Next Step, the date is set to "
                     "today. If the clock started earlier, change it. Otherwise the deadline shown is too late."),
                p("For example, a warning was issued on March 2 and the contract allows 7 days. You open the grievance "
                  "on March 7:"),
                table(("Date of Current Step", "Deadline shown", "Real deadline"),
                      ("March 7 (left as filled in)", "March 14", "<strong>March 9: missed</strong>"),
                      ("March 2 (the day it was issued)", "March 9", "March 9")),
                ul("<strong>Always compare the deadline with the contract itself.</strong> You can type over it, for "
                   "example if the employer agrees to more time. Get that in writing and attach it.",
                   "Business days skip weekends, but <strong>not holidays</strong>. Adjust for those yourself.",
                   "Some steps have no set number of days. Then no deadline is filled in and "
                   "<strong>no reminder is made</strong>. Enter a date yourself so it isn't forgotten."),
                p("The handling steward gets a to-do for the deadline, and it moves if the date changes."),
            ]),
            ("Moving through the steps", [
                p("The bar at the top shows where the grievance is in its procedure."),
                flow(("fa-gavel", "Act on this step"), ("fa-envelope-o", "Employer answers"),
                     ("fa-forward", "Next Step"), ("fa-calendar-check-o", "Check the date")),
                p("<strong>Stay on the current step until the employer answers</strong>, or until their time to answer "
                  "runs out. If it isn't resolved:"),
                steps("Click <strong>Next Step</strong>.",
                      "Change <strong>Date of Current Step</strong> to the day their answer arrived, if that wasn't "
                      "today.",
                      "Check the new deadline, then log a note saying what they answered and attach it."),
                shot(M, "next_step.png", "The top of a grievance at Step 2, with the Next Step button and the steps "
                     "shown as a bar", "Next Step moves the grievance on and works out a new deadline."),
                note("Waiting on the employer", "Once you've filed, the deadline box still shows your own filing date. "
                     "Change it to the day their answer is due, so the reminder comes when you need to chase it."),
                note("If they don't answer in time", "Many contracts then let the union go to the next step. The "
                     "procedure's notes say what yours does: "
                     + path("Union", "Configuration", "Grievance Procedures") + "."),
            ]),
            ("What's due, and what's late", [
                p(path("Union", "Grievances") + " opens on the open ones. Overdue grievances are red."),
                shot(M, "list.png", "The list of open grievances with their step and deadline; one row past its "
                     "deadline is red", "red means the deadline has passed and it's still open."),
                ul("<strong>Deadline Passed</strong>, under Filters, shows only the late ones.",
                   "Group by <strong>Steward</strong> to see who's carrying the most.",
                   "<strong>My Day</strong> lists yours, nearest deadline first."),
                tip("Going on leave?", "Change the <strong>Handling Steward</strong> on your open grievances. The "
                    "reminder moves to them."),
            ]),
        ]),
        ("Working the case", [
            ("Messages, documents and Weingarten meetings", [
                p("Keep everything about the case on the grievance, so another steward could take over tomorrow."),
                ul("<strong>Log note</strong> for anything internal.",
                   "The paperclip for documents: the filed form, the employer's answers, schedules, photos.",
                   "<strong>Send message</strong> to write to HR. Add them to <strong>To</strong> yourself; they're "
                   "never added for you. Their reply comes back to the grievance."),
                p("If it began with a Weingarten meeting, open that meeting and choose the grievance under "
                  "<strong>Related Grievance</strong>. It then shows on the grievance's <strong>Weingarten "
                  "Meetings</strong> tab, notes and all."),
                warn("Keep it private", "Every steward can read every grievance. Leave out medical details the case "
                     "doesn't need, and never include patient information."),
            ]),
            ("Grievances the employer files", [
                p("Some contracts let the employer file a grievance against the union. Record it the same way: choose "
                  "the procedure marked as filed by the <strong>Employer</strong>, and <strong>Filed By</strong> "
                  "changes to match."),
                p("Contact your union representative the same day. The union's time to answer may already be "
                  "running."),
            ]),
            ("Closing it", [
                steps("Set the <strong>Outcome</strong>: Granted, Denied, Settled, Withdrawn, or Dismissed - Missed "
                      "Deadline.",
                      "Write what was agreed in the <strong>Notes</strong> tab, and attach the signed settlement.",
                      "Change the <strong>State</strong> to <strong>Closed</strong>. The closing date is filled in and "
                      "the reminder goes away."),
                p("Then tell the member, whatever the result. If you won, tell their coworkers too, without private "
                  "details."),
                tip("Closed doesn't mean gone", "Remove the <strong>Open</strong> filter to find past grievances. How a "
                    "similar case ended is often your best argument in the next one."),
            ]),
        ]),
    ],
    "quiz": [
        ("A member was disciplined on Monday and you open the grievance on Thursday. What goes in Date of Current "
         "Step?", ["Thursday, the day you opened it", "Monday, the day of the discipline",
                   "Leave it empty"], 1),
        ("When do you click Next Step?",
         ["As soon as you've filed at the current step", "Every Friday",
          "When the employer has answered, or their time has run out, and it isn't resolved"], 2),
        ("A step has no set number of days in the contract. What should you do?",
         ["Enter a deadline yourself, so there's a reminder", "Nothing: Odoo will remind you anyway",
          "Close the grievance"], 0),
        ("You've saved a new grievance in Odoo. Has the employer received it?",
         ["Yes, Odoo emails it to HR", "No, you still file it the way the contract says",
          "Yes, if an HR rep is listed on it"], 1),
        ("Who gets the deadline reminder?",
         ["Every steward", "The HR rep", "The Handling Steward"], 2),
    ],
}
