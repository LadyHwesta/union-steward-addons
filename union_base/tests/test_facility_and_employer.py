# -*- coding: utf-8 -*-
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestFacilities(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Facility, Unit, Contract = cls.env["union.facility"], cls.env["union.unit"], cls.env["union.contract"]
        employer = cls.env["res.partner"].create({"name": "Valley Health", "is_company": True})
        cls.valley = Facility.create({"name": "Valley Hospital", "employer_id": employer.id})
        cls.hill = Facility.create({"name": "Hill Hospital", "employer_id": employer.id})
        rn = Contract.create({"name": "Valley RN Contract", "employer_id": employer.id})
        other = Contract.create({"name": "Valley Service Contract", "employer_id": employer.id})
        hill = Contract.create({"name": "Hill Contract", "employer_id": employer.id})
        cls.nurses = Unit.create({"name": "Nurses", "facility_id": cls.valley.id, "contract_id": rn.id})
        cls.service = Unit.create({"name": "Service", "facility_id": cls.valley.id, "contract_id": other.id})
        cls.hill_unit = Unit.create({"name": "All Staff", "facility_id": cls.hill.id, "contract_id": hill.id})

    def test_a_facility_with_one_unit_fills_it_in(self):
        member = self.env["res.partner"].create({"name": "Pat", "union_facility_id": self.hill.id})
        self.assertEqual(member.bargaining_unit_id, self.hill_unit)
        self.assertEqual(member.union_contract_id.name, "Hill Contract")

    def test_a_facility_with_two_units_leaves_the_choice(self):
        member = self.env["res.partner"].create({"name": "Sam", "union_facility_id": self.valley.id})
        self.assertFalse(member.bargaining_unit_id)

    def test_a_unit_sets_its_facility(self):
        member = self.env["res.partner"].create({"name": "Lee", "bargaining_unit_id": self.nurses.id})
        self.assertEqual(member.union_facility_id, self.valley)
        self.assertEqual(self.nurses.display_name, "Valley Hospital: Nurses")

    def test_moving_facility_drops_the_old_unit(self):
        member = self.env["res.partner"].create({"name": "Kim", "bargaining_unit_id": self.nurses.id})
        member.union_facility_id = self.hill
        self.assertEqual(member.bargaining_unit_id, self.hill_unit)
        member.union_facility_id = self.valley
        self.assertFalse(member.bargaining_unit_id, "two units at Valley: someone has to choose")

    def test_form_onchange_defaults_the_unit(self):
        member = self.env["res.partner"].new({"name": "Jo", "bargaining_unit_id": self.nurses.id})
        member.union_facility_id = self.hill
        member._onchange_union_facility_id()
        self.assertEqual(member.bargaining_unit_id, self.hill_unit)


@tagged("post_install", "-at_install")
class TestEmployerContacts(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Partner = cls.env["res.partner"]
        cls.vp = Partner.create({"name": "Vera VP", "function": "VP Human Resources",
                                 "employer_role": "hr", "email": "vera@employer.example"})
        cls.director = Partner.create({"name": "Dan Director", "function": "HR Director",
                                       "employer_role": "hr", "employer_reports_to_id": cls.vp.id,
                                       "email": "dan@employer.example"})
        cls.rep = Partner.create({"name": "Rita Rep", "function": "Labor Relations Specialist",
                                  "employer_role": "hr", "employer_reports_to_id": cls.director.id,
                                  "email": "rita@employer.example"})
        cls.member = Partner.create({"name": "Member Mo", "email": "mo@example.com"})

    def test_chain_of_command(self):
        self.assertEqual(self.rep.employer_chain,
                         "Dan Director (HR Director) › Vera VP (VP Human Resources)")
        self.assertIn(self.director, self.vp.employer_report_ids)

    def test_no_reporting_loops(self):
        with self.assertRaises(ValidationError):
            self.vp.employer_reports_to_id = self.rep

    def test_never_a_login_or_portal_access(self):
        with self.assertRaises(ValidationError):
            self.env["res.users"].create({
                "name": "Rita Rep", "login": "rita_rep", "partner_id": self.rep.id,
                "group_ids": [(6, 0, [self.env.ref("base.group_portal").id])]})
        user = self.env["res.users"].create({"name": "Has Login", "login": "has_login_x"})
        with self.assertRaises(ValidationError):
            user.partner_id.employer_role = "management"

    def test_never_a_member_or_steward(self):
        with self.assertRaises(ValidationError):
            self.rep.is_steward = True

    def test_never_a_follower(self):
        with self.assertRaises(UserError):
            self.member.message_subscribe(partner_ids=[self.rep.id])
        # Code paths that add followers quietly leave them out instead.
        self.member._message_subscribe(partner_ids=[self.rep.id, self.director.id])
        self.assertFalse(self.member.message_partner_ids & (self.rep | self.director))

    def test_never_suggested_as_a_recipient(self):
        self.member.message_post(body="Hi from HR", message_type="email",
                                 subtype_xmlid="mail.mt_comment", author_id=self.rep.id,
                                 email_from=self.rep.email)
        suggested = self.member._message_get_suggested_recipients(reply_discussion=True)
        self.assertNotIn(self.rep.id, [r["partner_id"] for r in suggested])
        self.assertNotIn("rita@employer.example", [r["email"] for r in suggested])
        # Replying to their own email on purpose still offers them.
        message = self.member.message_ids.filtered(lambda m: m.author_id == self.rep)[:1]
        suggested = self.member._message_get_suggested_recipients(reply_message=message)
        self.assertIn(self.rep.id, [r["partner_id"] for r in suggested])
