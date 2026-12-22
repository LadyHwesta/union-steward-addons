from build_course_data import note, p, path, shot, steps, tip, ul, warn

M = "union_elearning_organizing"

COURSE = {
    "module": M, "xmlid": "channel_organizing", "name": "Organizing and Outreach",
    "description": "Plan a direct action, split the list of people to reach between your team, keep up with replies, "
                   "and email the membership.",
    "groups": ["union_base.group_union_steward"],
    "sections": [
        ("Direct actions", [
            ("Planning an action", [
                p("A petition, a button day, a rally: anything members do together to move the employer goes under "
                  "<strong>Direct Actions</strong>."),
                steps("Open " + path("Union", "Direct Actions") + " and click <strong>New</strong>.",
                      "Name it so everyone will recognize it, and choose the <strong>Action Type</strong> and "
                      "<strong>Date</strong>.",
                      "Choose the <strong>Organizer</strong>. With none, it shows on every steward's My Day as "
                      "<em>No organizer</em>, for someone to take.",
                      "Add the <strong>Units</strong> it's for and the <strong>Participants</strong> helping run it.",
                      "In the notes, write what you're asking for, who can say yes to it, and your turnout goal."),
                shot(M, "action.png", "A planned petition with its date, organizer, units and participants, and notes "
                     "giving the ask, the target and the goal", "the ask, who can grant it, and the goal, in one place."),
                tip("Set a goal you can count", "<em>70% of both units signed by the 30th</em> tells you whether "
                    "you're ready. <em>Good turnout</em> doesn't."),
                p("Afterwards, click <strong>Completed</strong> in the bar at the top, and note how many took part and what the employer "
                  "said. Completed actions count in the activity graph on My Day."),
            ]),
        ]),
        ("Reaching people", [
            ("Building and sharing out the list", [
                p("An action's <strong>Outreach</strong> tab turns <em>we should talk to everyone</em> into a list with "
                  "a name next to each person."),
                steps("On the <strong>Outreach</strong> tab, add your <strong>Outreach Team</strong>. They need a login "
                      "here.",
                      "Click <strong>Add Contacts</strong>, choose people and click <strong>Add</strong>. Anyone already "
                      "on the list is skipped.",
                      "Leave <strong>Split between the team now</strong> ticked to share them out evenly, or click "
                      "<strong>Split Between Team</strong> later. People already assigned stay where they are."),
                shot(M, "outreach_tab.png", "The Outreach tab with the team, a list of contacts each assigned to a "
                     "teammate with a status, and the buttons to add and split", "everyone has someone looking after them."),
                tip("Add a whole group at once", "In Contacts, use the list view to select people, then "
                    + path("Actions", "Add to Outreach List") + "."),
                note("Better matches", "An even split is only a start. If someone knows a coworker well, change "
                     "<strong>Assigned To</strong> on that row."),
            ]),
            ("Working your share", [
                p(path("Union", "My Outreach") + " shows the people assigned to you who are still open. Switch to the "
                  "board to see them by status:"),
                shot(M, "outreach_board.png", "A board with a column for each status, starting with To Contact, "
                     "Contacted, Replied and Follow Up, and a card for each person", "drag a card as things move along."),
                steps("Talk to them. A conversation beats an email.",
                      "Open their card, set the status, and write what you heard in the notes.",
                      "If you promised to get back to them, set an <strong>Activity</strong> with a date."),
                p("<strong>To email instead</strong>, first write the message on the action's Outreach tab. "
                  "<code>{first_name}</code> and <code>{my_name}</code> are filled in for each person. Then:"),
                ul("<strong>Email</strong> on one person opens the message for you to read and change before sending.",
                   "In the list, select several and click <strong>Send Intro Email</strong>. It writes only to your own "
                   "people who are still <em>To Contact</em>."),
                p("Their status changes to <em>Contacted</em>. When they answer, it changes to <em>Replied</em> and "
                  "you're notified."),
                warn("Think about where it lands", "Use personal email addresses, not work ones. The employer may be "
                     "able to read mail on its own systems."),
            ]),
        ]),
        ("Emailing the membership", [
            ("Mailing lists that look after themselves", [
                p("Two kinds of list are kept up to date for you as members join, move or leave:"),
                ul("<strong>All Members</strong>: everyone with a facility or unit and an email address.",
                   "<strong>One list for each bargaining unit</strong>, named after it."),
                steps("Open " + path("Union", "Member Emails") + " and click <strong>New</strong>.",
                      "Write the <strong>Subject</strong>. Under <strong>Recipients</strong>, keep <em>Mailing "
                      "List</em> and choose the list.",
                      "Choose a layout and write the message.",
                      "Click <strong>Test</strong> to send it to yourself. Read it on your phone, and click every link.",
                      "Click <strong>Send</strong>, or <strong>Schedule</strong> to choose a time."),
                shot(M, "mailing.png", "A new member email with a subject and the Service and Technical unit's mailing "
                     "list chosen as the recipients", "check the list twice: a sent email can't be taken back."),
                note("Don't see Member Emails?", "It needs the <strong>Email Marketing</strong> right. Ask whoever "
                     "manages logins."),
                ul("Someone who unsubscribes from All Members stays unsubscribed, even if they change units.",
                   "HR and management are never on these lists.",
                   "Missing someone? Check that their record has an email address and a unit."),
                warn("Never about one person's case", "Grievances, discipline and hardship requests don't belong in a "
                     "mass email, even without names. People can often guess."),
            ]),
        ]),
    ],
    "quiz": [
        ("What does Split Between Team do to people who are already assigned?",
         ["Shares everyone out again from the start", "Leaves them with whoever has them",
          "Removes them from the list"], 1),
        ("You select ten people and click Send Intro Email. Who gets it?",
         ["All ten", "Everyone on the action's list",
          "Those assigned to you who haven't been contacted and have an email address"], 2),
        ("A member moves to another unit. What happens to the mailing lists?",
         ["They move to the new unit's list by themselves", "You have to change the lists by hand",
          "They're removed from All Members"], 0),
        ("Which is the more useful goal for a petition?",
         ["As many signatures as possible", "70% of the unit signed by the 30th", "Good turnout"], 1),
    ],
}
