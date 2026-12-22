# -*- coding: utf-8 -*-
import re

from odoo.tests import TransactionCase, tagged
from odoo.tools import file_path


@tagged("post_install", "-at_install")
class TestCourse(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.channel = cls.env.ref("union_elearning_hardship_fund.channel_hardship_fund")
        cls.lessons = cls.channel.slide_content_ids.filtered(lambda s: s.slide_category == "article")
        cls.html = "".join(cls.lessons.mapped("html_content"))

    def test_published_and_only_for_members(self):
        self.assertTrue(self.channel.is_published)
        self.assertTrue(self.channel.image_1920)
        self.assertEqual((self.channel.visibility, self.channel.enroll), ("members", "invite"))
        self.assertEqual(self.channel.enroll_group_ids, self.env.ref("union_hardship_fund.group_hardship_committee"))

    def test_structure(self):
        self.assertEqual(len(self.channel.slide_ids.filtered("is_category")), 4)
        self.assertEqual(len(self.lessons), 9)
        self.assertFalse(self.channel.slide_ids.filtered(lambda s: not s.is_published))

    def test_quiz_has_one_right_answer_each(self):
        quiz = self.channel.slide_content_ids.filtered(lambda s: s.slide_category == "quiz")
        self.assertEqual(len(quiz.question_ids), 5)
        for question in quiz.question_ids:
            self.assertFalse(question.answers_validation_error)
            self.assertEqual(len(question.answer_ids.filtered("is_correct")), 1)

    def test_screenshots_exist(self):
        images = re.findall(r'src="/([^"]+\.png)"', self.html)
        self.assertTrue(images)
        for image in images:
            self.assertTrue(file_path(image))

    def test_menus_named_in_lessons_exist(self):
        names = set(self.env["ir.ui.menu"].search([]).mapped("name"))
        for name in ('Hardship Fund', 'Requests', 'Committee', 'Fund Settings', 'Journal Entries'):
            self.assertIn(name, names)
