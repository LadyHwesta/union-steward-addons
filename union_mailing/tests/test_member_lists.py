# -*- coding: utf-8 -*-
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestMemberLists(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.all_members = cls.env.ref("union_mailing.list_all_members")
        cls.valley = cls.env["union.facility"].create({"name": "Valley Hospital"})
        cls.hill = cls.env["union.facility"].create({"name": "Hill Hospital"})
        Unit = cls.env["union.unit"]
        cls.nurses = Unit.create({"name": "Nurses", "facility_id": cls.valley.id})
        cls.service = Unit.create({"name": "Service", "facility_id": cls.valley.id})
        cls.hill_unit = Unit.create({"name": "All Staff", "facility_id": cls.hill.id})

    def _lists(self, partner, opted_in=True):
        contact = self.env["mailing.contact"].search([("union_partner_id", "=", partner.id)])
        subs = contact.subscription_ids
        if opted_in:
            subs = subs.filtered(lambda s: not s.opt_out)
        return subs.list_id

    def test_each_unit_has_its_own_list(self):
        self.assertEqual(self.nurses.mailing_list_id.name, "Valley Hospital: Nurses")
        self.valley.name = "Valley Medical Center"
        self.assertEqual(self.nurses.mailing_list_id.name, "Valley Medical Center: Nurses")

    def test_a_new_member_joins_all_members_and_their_unit(self):
        member = self.env["res.partner"].create({
            "name": "Ana", "email": "ana@example.com", "bargaining_unit_id": self.nurses.id})
        self.assertEqual(self._lists(member), self.all_members | self.nurses.mailing_list_id)

    def test_moving_facility_moves_the_unit_list(self):
        member = self.env["res.partner"].create({
            "name": "Ana", "email": "ana@example.com", "bargaining_unit_id": self.nurses.id})
        member.union_facility_id = self.hill
        self.assertEqual(self._lists(member), self.all_members | self.hill_unit.mailing_list_id)

    def test_unsubscribed_stays_unsubscribed_after_a_move(self):
        member = self.env["res.partner"].create({
            "name": "Bo", "email": "bo@example.com", "bargaining_unit_id": self.nurses.id})
        contact = self.env["mailing.contact"].search([("union_partner_id", "=", member.id)])
        contact.subscription_ids.write({"opt_out": True})
        member.bargaining_unit_id = self.service
        self.assertFalse(self._lists(member))
        self.assertIn(self.service.mailing_list_id, self._lists(member, opted_in=False))

    def test_email_change_and_archiving(self):
        member = self.env["res.partner"].create({
            "name": "Cy", "email": "cy@example.com", "bargaining_unit_id": self.nurses.id})
        member.email = "cy.new@example.com"
        contact = self.env["mailing.contact"].search([("union_partner_id", "=", member.id)])
        self.assertEqual(contact.email, "cy.new@example.com")
        member.active = False
        self.assertFalse(self._lists(member))

    def test_lists_not_made_by_us_are_left_alone(self):
        member = self.env["res.partner"].create({
            "name": "Di", "email": "di@example.com", "bargaining_unit_id": self.nurses.id})
        news = self.env["mailing.list"].create({"name": "Newsletter"})
        contact = self.env["mailing.contact"].search([("union_partner_id", "=", member.id)])
        self.env["mailing.subscription"].create({"contact_id": contact.id, "list_id": news.id})
        member.bargaining_unit_id = self.service
        self.assertIn(news, self._lists(member))

    def test_employer_contacts_and_people_without_email_are_never_listed(self):
        rep = self.env["res.partner"].create({"name": "HR", "email": "hr@employer.example",
                                              "employer_role": "hr"})
        nomail = self.env["res.partner"].create({"name": "No Mail", "bargaining_unit_id": self.nurses.id})
        self.assertFalse(self._lists(rep))
        self.assertFalse(self._lists(nomail))
