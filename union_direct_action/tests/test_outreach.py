# -*- coding: utf-8 -*-
from psycopg2 import IntegrityError

from odoo.exceptions import UserError
from odoo.tests import TransactionCase, new_test_user, tagged
from odoo.tools import mute_logger


@tagged("post_install", "-at_install")
class TestOutreach(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        groups = "base.group_user,union_base.group_union_steward"
        cls.ana = new_test_user(cls.env, login="ana", name="Ana Lopez",
                                email="ana@example.com", groups=groups)
        cls.ben = new_test_user(cls.env, login="ben", name="Ben Ortiz",
                                email="ben@example.com", groups=groups)
        cls.cam = new_test_user(cls.env, login="cam", name="Cam Ng",
                                email="cam@example.com", groups=groups)
        cls.contacts = cls.env["res.partner"].create([
            {"name": f"Organizer {i:02d}", "email": f"org{i:02d}@example.org"}
            for i in range(1, 8)])
        cls.action = cls.env["union.direct_action"].create({
            "name": "Hardship fund outreach",
            "action_type": "outreach",
            "team_user_ids": [(6, 0, (cls.ana | cls.ben | cls.cam).ids)],
            "outreach_subject": "A hardship fund for all of us",
            "outreach_body": "<p>Hi {first_name}, this is {my_name}.</p>",
        })

    def _add(self, partners, split=True):
        self.env["union.outreach.add"].create({
            "action_id": self.action.id,
            "partner_ids": [(6, 0, partners.ids)],
            "split": split,
        }).action_add()
        return self.action.outreach_ids

    def test_split_is_even_and_keeps_assignments(self):
        rows = self._add(self.contacts[:6], split=False)
        rows[0].user_id = self.cam
        self.action.action_split_outreach()
        counts = {u: len(rows.filtered(lambda r, u=u: r.user_id == u))
                  for u in (self.ana, self.ben, self.cam)}
        self.assertEqual(sorted(counts.values()), [2, 2, 2])
        self.assertEqual(rows[0].user_id, self.cam, "an existing assignment is kept")
        self.assertEqual(self.action.outreach_unassigned_count, 0)

    def test_add_skips_duplicates_and_splits_new(self):
        self._add(self.contacts[:3])
        rows = self._add(self.contacts[:5])
        self.assertEqual(len(rows), 5)
        self.assertFalse(rows.filtered(lambda r: not r.user_id))

    def test_unique_per_action(self):
        self._add(self.contacts[:1], split=False)
        with mute_logger("odoo.sql_db"), self.assertRaises(IntegrityError):
            self.env["union.outreach"].create({
                "action_id": self.action.id, "partner_id": self.contacts[0].id})

    def test_split_needs_a_team(self):
        self.action.team_user_ids = False
        self._add(self.contacts[:2], split=False)
        with self.assertRaises(UserError):
            self.action.action_split_outreach()

    def test_assignee_follows_row(self):
        row = self._add(self.contacts[:1])
        self.assertIn(row.user_id.partner_id, row.message_partner_ids)

    def test_send_intro_only_own_to_contact_rows(self):
        rows = self._add(self.contacts[:6])
        mine = rows.filtered(lambda r: r.user_id == self.ana)
        others = rows - mine
        mine[0].state = "on_board"
        rows.with_user(self.ana).action_send_intro()
        sent = mine[1:]
        for row in sent:
            self.assertEqual(row.state, "contacted")
            self.assertTrue(row.last_contact_date)
            msg = row.message_ids.filtered(lambda m: m.message_type == "comment")[:1]
            self.assertIn(row.partner_id, msg.partner_ids)
            first = row.partner_id.name.split()[0]
            self.assertIn(f"Hi {first}, this is Ana Lopez.", msg.body)
        self.assertEqual(mine[0].state, "on_board")
        self.assertTrue(all(r.state == "to_contact" for r in others))

    def test_send_intro_none_of_mine(self):
        rows = self._add(self.contacts[:3])
        theirs = rows.filtered(lambda r: r.user_id != self.ana)
        with self.assertRaises(UserError):
            theirs.with_user(self.ana).action_send_intro()

    def test_send_intro_needs_message(self):
        rows = self._add(self.contacts[:3])
        self.action.outreach_body = False
        with self.assertRaises(UserError):
            rows.with_user(self.ana).action_send_intro()

    def test_placeholders_are_escaped(self):
        self.contacts[0].name = "<b>Eve</b> Smith"
        row = self._add(self.contacts[:1])
        body = row.with_user(self.ben)._outreach_render(self.action.outreach_body)
        self.assertIn("&lt;b&gt;Eve&lt;/b&gt;", body)
        self.assertNotIn("<b>Eve", body)

    def test_note_does_not_count_as_contact(self):
        row = self._add(self.contacts[:1])
        row.message_post(body="called, left voicemail", subtype_xmlid="mail.mt_note",
                         message_type="comment")
        self.assertEqual(row.state, "to_contact")

    def test_reply_moves_to_replied(self):
        row = self._add(self.contacts[:1])
        row.state = "contacted"
        row.message_post(body="Count me in", message_type="email",
                         author_id=row.partner_id.id, subtype_xmlid="mail.mt_comment")
        self.assertEqual(row.state, "replied")
        row.state = "on_board"
        row.message_post(body="Thanks again", message_type="email",
                         author_id=row.partner_id.id, subtype_xmlid="mail.mt_comment")
        self.assertEqual(row.state, "on_board", "a later stage isn't reopened")

    def test_email_button_prefills_composer(self):
        row = self._add(self.contacts[:1])
        action = row.with_user(row.user_id).action_send_email()
        ctx = action["context"]
        self.assertEqual(ctx["default_partner_ids"], row.partner_id.ids)
        self.assertEqual(ctx["default_subject"], "A hardship fund for all of us")
        self.assertIn("Hi Organizer", ctx["default_body"])

    def test_wizard_from_contacts_selection(self):
        wizard = self.env["union.outreach.add"].with_context(
            active_model="res.partner", active_ids=self.contacts[:2].ids,
        ).create({"action_id": self.action.id})
        self.assertEqual(wizard.partner_ids, self.contacts[:2])

    def _attach_summary(self):
        attachment = self.env["ir.attachment"].create({
            "name": "summary.pdf", "raw": b"%PDF-1.4 one page",
            "res_model": "union.direct_action", "res_id": self.action.id})
        self.action.outreach_attachment_ids = attachment
        return attachment

    def test_send_intro_attaches_the_actions_files(self):
        original = self._attach_summary()
        rows = self._add(self.contacts[:3])
        mine = rows.filtered(lambda r: r.user_id == self.ana)
        mine.with_user(self.ana).action_send_intro()
        for row in mine:
            msg = row.message_ids.filtered(lambda m: m.message_type == "comment")[:1]
            self.assertEqual(msg.attachment_ids.mapped("name"), ["summary.pdf"])
            self.assertEqual(msg.attachment_ids.raw, b"%PDF-1.4 one page")
            self.assertNotEqual(msg.attachment_ids, original, "each email holds its own copy")
            self.assertEqual(msg.attachment_ids.res_id, row.id)

    def test_email_button_attaches_the_actions_files(self):
        self._attach_summary()
        row = self._add(self.contacts[:1])
        ctx = row.with_user(row.user_id).action_send_email()["context"]
        attachments = self.env["ir.attachment"].browse(ctx["default_attachment_ids"])
        self.assertEqual(attachments.mapped("name"), ["summary.pdf"])
        self.assertEqual(attachments.res_model, "mail.compose.message")
