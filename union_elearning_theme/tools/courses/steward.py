from build_course_data import flow, note, p, path, shot, steps, tip, ul, warn

M = "union_elearning_steward"

COURSE = {
    "module": M, "xmlid": "channel_steward", "name": "Steward Essentials",
    "description": "The everyday basics for a steward: your day at a glance, members and their contracts, "
                   "the employer's people, and representing someone in a Weingarten meeting.",
    "groups": ["union_base.group_union_steward"],
    "sections": [
        ("Finding your way", [
            ("Your day on My Day", [
                p("<strong>My Day</strong> gathers what needs you into one page, so you don't have to look through "
                  "every menu. Open it from the apps menu."),
                ul("<strong>Union activity</strong>: grievances, Weingarten meetings and direct actions over the last "
                   "12 weeks.",
                   "<strong>Weingarten meetings</strong> and <strong>Direct actions</strong>: what's coming up for you.",
                   "<strong>Grievances</strong>: the open ones you handle, nearest deadline first. Overdue ones say "
                   "<em>Was due</em>.",
                   "<strong>Outreach</strong>: people you've agreed to contact, with replies at the top.",
                   "<strong>Courses to take</strong>: courses you haven't finished, with any due date."),
                shot(M, "my_day.png", "My Day for a steward, with the union activity graph across the top, coming "
                     "meetings on the left and grievances with their deadlines on the right",
                     "a steward's day: click any item to open it."),
                p("Below your own work are items nobody has yet, marked <em>New</em>, <em>No steward</em> or "
                  "<em>Unassigned</em>. Click <strong>Take</strong> to make one yours."),
                note("No Take button?", "It appears once your own contact is marked <strong>Is a Union "
                     "Steward</strong>. Whoever manages your members list can tick it."),
                tip("Make it your start page", "Click your name, then <strong>My Preferences</strong>, and tick "
                    "<strong>Start on My Day</strong>."),
            ]),
            ("Members and their contract", [
                p("The first questions are usually <em>who is this, and what does their contract say?</em> Both are on "
                  "the member's record."),
                steps("Open " + path("Union", "Members") + " and search for their name.",
                      "Open their record and go to the <strong>Membership</strong> tab.",
                      "Check their <strong>Facility</strong>, <strong>Bargaining Unit</strong> and "
                      "<strong>Contract</strong>. Two people in the same building can be in different units, with "
                      "different contracts.",
                      "Their <strong>Shift</strong> is there too, with the contract's shift and differential terms "
                      "beside it."),
                shot(M, "member.png", "A member's Membership tab showing facility, bargaining unit, contract, job "
                     "classification, shift and the contract's differential terms",
                     "a member's unit decides which contract, and which deadlines, apply."),
                note("Can't change a member?", "Reading is open to every steward. Adding or editing people needs the "
                     "<strong>Contact: Creation</strong> right as well. Send corrections to whoever keeps the list."),
                p("Need another steward? " + path("Union", "Stewards") + " lists them all, with their shift and the "
                  "units they represent."),
            ]),
            ("HR and management", [
                p(path("Union", "HR and Management") + " lists the employer's people: their title, the facilities they "
                  "cover and who they report to. Switch to the <strong>Hierarchy</strong> view to see the chain of "
                  "command."),
                shot(M, "hierarchy.png", "The employer's people as a chart: the Chief HR Officer at the top, with the "
                     "HR Manager and Director of Nursing below", "who reports to whom, before you walk into the room."),
                p("They're listed for reference only, and the system keeps them out of union business:"),
                ul("They can't be given a login.",
                   "They can't be made a follower, so they never get copies of your notes or messages.",
                   "They're never filled in for you as a recipient."),
                warn("Send message or Log note?", "On a grievance or meeting, <strong>Log note</strong> stays inside "
                     "the union. <strong>Send message</strong> can go outside. To write to HR, use Send message and add "
                     "them to <strong>To</strong> yourself. Read the To line every time before you send."),
            ]),
        ]),
        ("Weingarten meetings", [
            ("What the right is", [
                p("A member who's called into an <strong>investigatory interview</strong>, one they reasonably believe "
                  "could lead to discipline, can ask for a union representative. It's called a Weingarten right, after "
                  "a 1975 US Supreme Court case."),
                p("The part people miss: <strong>the member has to ask.</strong> Unless your contract says otherwise, "
                  "the employer doesn't have to offer. Once they ask, the employer can:"),
                ul("wait until a representative arrives and has had time to talk privately with the member;",
                   "end the interview; or",
                   "let the member choose between going on without a representative and ending the interview."),
                p("It usually doesn't cover a meeting held only to hand over discipline that's already decided, or to "
                  "give instructions or training. Your contract may give more."),
                flow(("fa-hand-paper-o", "Member asks"), ("fa-comments-o", "You talk privately"),
                     ("fa-users", "The meeting"), ("fa-pencil", "Notes the same day")),
                warn("This is a summary, not legal advice", "Rules differ for public employers, and your contract may "
                     "add rights. If you're unsure, ask your union representative before the meeting."),
            ]),
            ("Recording a meeting, before and after", [
                p("Add the meeting as soon as you hear about it. If nobody can go yet, add it anyway: it shows on every "
                  "steward's My Day as <em>No steward</em>."),
                steps("Open " + path("Union", "Weingarten Meetings") + " and click <strong>New</strong>.",
                      "Choose the <strong>Employee</strong>. Their facility and unit, and the facility's HR rep, are "
                      "filled in for you.",
                      "Enter the <strong>Subject</strong> and add yourself under <strong>Steward(s) "
                      "Representing</strong>.",
                      "Fill in <strong>Release Requested On</strong> (when you asked to be released from work) and "
                      "<strong>Scheduled Date</strong>, then click <strong>Scheduled</strong> in the bar at the top."),
                shot(M, "meeting_late.png", "A Weingarten meeting with a yellow warning that release was requested less "
                     "than 48 hours before the meeting", "asked for release too late: the form warns you."),
                p("Many contracts set how far ahead a steward must ask to be released. If yours does, the form shows a "
                  "warning when the request was later than that, and the meeting turns red in the list. If you see it, "
                  "ask for a later time or talk to your union representative."),
                p("<strong>Straight after the meeting</strong>, while it's fresh:"),
                steps("List anyone else from management who was there in <strong>Others Present</strong>.",
                      "In the notes, write the reason given for the meeting, the main questions and answers, any "
                      "witnesses named, any documents shown, and what happens next.",
                      "Click <strong>Completed</strong> in the bar at the top."),
                shot(M, "meeting_done.png", "A completed Weingarten meeting with notes on the purpose, questions, "
                     "documents shown and next step", "notes someone else could pick up and use."),
                tip("Set yourself a reminder", "If management promised an answer by Friday, click "
                    "<strong>Activity</strong> on the meeting and set a to-do for Friday."),
            ]),
        ]),
    ],
    "quiz": [
        ("When does a member have a right to a union representative in an investigatory interview?",
         ["Always: the employer has to provide one", "When the member asks for one",
          "Only once a grievance has been filed"], 1),
        ("You want to keep a thought about a case inside the union. What do you use?",
         ["Log note", "Send message", "An email to the HR rep"], 0),
        ("A Weingarten meeting shows a yellow warning. What does it mean?",
         ["The member's dues have lapsed", "The meeting has been cancelled",
          "Release was requested later than the contract requires"], 2),
        ("Where do you see which contract covers a member?",
         ["On the Membership tab of their record", "In the HR and Management list", "In My Outreach"], 0),
    ],
}
