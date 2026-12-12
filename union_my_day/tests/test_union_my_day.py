from datetime import timedelta

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestUnionMyDay(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        groups = "base.group_user,union_base.group_union_steward"
        cls.ana = new_test_user(cls.env, login="ana_md", name="Ana Steward", groups=groups)
        cls.ben = new_test_user(cls.env, login="ben_md", name="Ben Steward", groups=groups)
        cls.member_user = new_test_user(cls.env, login="mo_md", name="Mo Member", groups="base.group_user")
        (cls.ana | cls.ben).partner_id.is_steward = True
        cls.worker = cls.env["res.partner"].create({"name": "Wren Worker"})
        employer = cls.env["res.partner"].create({"name": "Test Employer", "is_company": True})
        contract = cls.env["union.contract"].create({"name": "Test contract", "employer_id": employer.id})
        cls.track = cls.env["union.grievance.track"].create({
            "name": "Contract interpretation", "contract_id": contract.id})
        cls.today = fields.Date.context_today(cls.env.user)

    def _day(self, user):
        return {s["key"]: s for s in self.env["my.day"].with_user(user).get_day()["sections"]}

    def _grievance(self, steward=None, **vals):
        return self.env["union.grievance"].create({
            "partner_id": self.worker.id, "track_id": self.track.id,
            "steward_id": steward.partner_id.id if steward else False, **vals})

    def test_members_see_no_union_sections(self):
        keys = self._day(self.member_user)
        self.assertFalse({k for k in keys if k.startswith("union_")})

    def test_grievances_mine_first_then_new_with_take(self):
        mine = self._grievance(self.ana, response_deadline_date=self.today - timedelta(days=1))
        theirs = self._grievance(self.ben)
        new = self._grievance()
        section = self._day(self.ana)["union_grievances"]
        ids = [i["id"] for i in section["items"]]
        self.assertEqual(ids, [mine.id, new.id], "mine, then nobody's; never another steward's")
        self.assertNotIn(theirs.id, ids)
        self.assertTrue(section["items"][0]["overdue"])
        self.assertEqual(section["items"][1]["buttons"][0]["method"], "action_my_day_take")
        self.assertEqual(section["count"], 1)

        new.with_user(self.ana).action_my_day_take()
        self.assertEqual(new.steward_id, self.ana.partner_id)
        with self.assertRaises(UserError):
            new.with_user(self.ben).action_my_day_take()

    def test_team_option_hides_new_items(self):
        self._grievance()
        self._day(self.ana)  # creates the setting rows
        self.env["my.day.section.setting"].search(
            [("user_id", "=", self.ana.id), ("key", "=", "union_grievances")]).include_team = False
        self.assertFalse(self._day(self.ana)["union_grievances"]["items"])

    def test_weingarten_and_actions(self):
        Meeting = self.env["union.weingarten_meeting"]
        mine = Meeting.create({"partner_id": self.worker.id, "steward_ids": [(6, 0, self.ana.partner_id.ids)],
                               "scheduled_date": fields.Datetime.now() + timedelta(days=2),
                               "state": "scheduled"})
        open_request = Meeting.create({"partner_id": self.worker.id, "state": "requested"})
        items = self._day(self.ana)["union_weingarten"]["items"]
        self.assertEqual([i["id"] for i in items], [mine.id, open_request.id])
        open_request.with_user(self.ana).action_my_day_take()
        self.assertIn(self.ana.partner_id, open_request.steward_ids)

        Action = self.env["union.direct_action"]
        team = Action.create({"name": "Button day", "action_type": "button_day",
                              "team_user_ids": [(6, 0, self.ana.ids)],
                              "organizer_id": self.ben.partner_id.id,
                              "date": fields.Datetime.now() + timedelta(days=3)})
        nobody = Action.create({"name": "Rally", "action_type": "rally"})
        items = self._day(self.ana)["union_actions"]["items"]
        self.assertEqual([i["id"] for i in items], [team.id, nobody.id])

    def test_outreach_replies_first_and_unassigned(self):
        action = self.env["union.direct_action"].create({"name": "Drive", "action_type": "outreach"})
        people = self.env["res.partner"].create([{"name": n} for n in ("Abe", "Bea", "Cy")])
        Row = self.env["union.outreach"]
        waiting = Row.create({"action_id": action.id, "partner_id": people[0].id, "user_id": self.ana.id})
        replied = Row.create({"action_id": action.id, "partner_id": people[1].id, "user_id": self.ana.id,
                              "state": "replied"})
        free = Row.create({"action_id": action.id, "partner_id": people[2].id})
        items = self._day(self.ana)["union_outreach"]["items"]
        self.assertEqual([i["id"] for i in items], [replied.id, waiting.id, free.id])
        free.with_user(self.ana).action_my_day_take()
        self.assertEqual(free.user_id, self.ana)

    def test_activity_graph_counts_weeks(self):
        self._grievance(self.ana)
        closed = self._grievance(self.ben)
        closed.state = "closed"
        self.assertEqual(closed.date_closed, self.today)
        section = self._day(self.ana)["union_activity"]
        self.assertEqual(section["column"], "top")
        data = {d["label"]: d["data"] for d in section["chart"]["datasets"]}
        self.assertEqual(len(section["chart"]["labels"]), 12)
        self.assertEqual(data["Grievances opened"][-1], 2, "the whole union, this week")
        self.assertEqual(data["Grievances closed"][-1], 1)

        self.env["my.day.section.setting"].search(
            [("user_id", "=", self.ana.id), ("key", "=", "union_activity")]).include_team = False
        data = {d["label"]: d["data"] for d in self._day(self.ana)["union_activity"]["chart"]["datasets"]}
        self.assertEqual(data["Grievances opened"][-1], 1, "only mine")
        self.assertEqual(data["Grievances closed"][-1], 0)

    def test_reopening_clears_date_closed(self):
        grievance = self._grievance(self.ana)
        grievance.state = "closed"
        grievance.state = "open"
        self.assertFalse(grievance.date_closed)

    def test_records_have_readable_names(self):
        grievance = self._grievance(self.ana)
        self.assertEqual(grievance.display_name, "Wren Worker: Contract interpretation")
        meeting = self.env["union.weingarten_meeting"].create(
            {"partner_id": self.worker.id, "subject": "Attendance"})
        self.assertEqual(meeting.display_name, "Wren Worker: Attendance")
