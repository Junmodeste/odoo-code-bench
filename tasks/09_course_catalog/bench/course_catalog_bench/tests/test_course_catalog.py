from psycopg2 import IntegrityError

from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, new_test_user, tagged
from odoo.tools import mute_logger

FAILURES = (ValidationError, IntegrityError)


@tagged("post_install", "-at_install")
class TestCourseCatalog(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Course = cls.env["course.course"]
        cls.python = Course.create({"name": "Python basics", "code": "PY101", "seat_count": 2})
        cls.odoo = Course.create({"name": "Odoo development", "code": "OD201", "level": "advanced", "seat_count": 3})
        cls.excel = Course.create({"name": "Spreadsheets", "code": "XL100", "seat_count": 1})
        cls.students = cls.env["res.partner"].create([{"name": f"Student {i}"} for i in range(4)])
        cls.env["course.enrollment"].create([
            {"course_id": cls.python.id, "partner_id": cls.students[0].id},
            {"course_id": cls.python.id, "partner_id": cls.students[1].id},
            {"course_id": cls.odoo.id, "partner_id": cls.students[0].id},
        ])

    def _expect_failure(self, func):
        with mute_logger("odoo.sql_db"), self.assertRaises(Exception) as ctx, self.cr.savepoint():
            func()
            self.env.flush_all()
        self.assertIsInstance(ctx.exception, FAILURES)

    def test_seats_left(self):
        self.assertEqual(self.python.seats_left, 0)
        self.assertEqual(self.odoo.seats_left, 2)
        self.assertEqual(self.excel.seats_left, 1)
        self.assertFalse(self.env["course.course"]._fields["seats_left"].store)

    def test_search_seats_left(self):
        Course = self.env["course.course"]
        mine = self.python | self.odoo | self.excel
        self.assertEqual(Course.search([("seats_left", ">", 0)]) & mine, self.odoo | self.excel)
        self.assertEqual(Course.search([("seats_left", "=", 0)]) & mine, self.python)
        self.assertEqual(Course.search([("seats_left", ">=", 2)]) & mine, self.odoo)
        self.assertEqual(Course.search([("seats_left", "<", 2)]) & mine, self.python | self.excel)
        self.assertEqual(Course.search([("seats_left", "<=", 1)]) & mine, self.python | self.excel)

    def test_display_name_and_name_search(self):
        self.assertEqual(self.python.display_name, "[PY101] Python basics")
        found = self.env["course.course"].name_search("OD201")
        self.assertIn(self.odoo.id, [course_id for course_id, _name in found])
        found = self.env["course.course"].name_search("Spreadsh")
        self.assertIn(self.excel.id, [course_id for course_id, _name in found])

    def test_unique_code(self):
        self._expect_failure(lambda: self.env["course.course"].create({"name": "Again", "code": "PY101"}))

    def test_unique_enrollment(self):
        self._expect_failure(lambda: self.env["course.enrollment"].create(
            {"course_id": self.odoo.id, "partner_id": self.students[0].id}
        ))

    def test_no_overbooking(self):
        with self.assertRaises(ValidationError):
            self.env["course.enrollment"].create({"course_id": self.python.id, "partner_id": self.students[2].id})
        self.env["course.enrollment"].create({"course_id": self.excel.id, "partner_id": self.students[3].id})
        self.assertEqual(self.excel.seats_left, 0)

    def test_stats(self):
        stats = self.env["course.course"].get_enrollment_stats()
        self.assertEqual(set(stats), {"beginner", "intermediate", "advanced"})
        before = dict(stats)
        self.env["course.enrollment"].create({"course_id": self.excel.id, "partner_id": self.students[3].id})
        self.env.invalidate_all()
        after = self.env["course.course"].get_enrollment_stats()
        self.assertEqual(after["beginner"], before["beginner"] + 1)
        self.assertEqual(after["intermediate"], before["intermediate"])
        self.assertGreaterEqual(after["advanced"], 1)

    def test_cascade_and_access(self):
        user = new_test_user(self.env, login="ocb_course", groups="base.group_user")
        self.env.invalidate_all()
        course = self.env["course.course"].with_user(user).create({"name": "Mine", "code": "MY1"})
        enrollment = self.env["course.enrollment"].with_user(user).create(
            {"course_id": course.id, "partner_id": self.students[2].id}
        )
        course.unlink()
        self.assertFalse(enrollment.exists())
