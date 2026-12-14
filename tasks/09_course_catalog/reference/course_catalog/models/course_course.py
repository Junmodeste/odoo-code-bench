import operator

from odoo import api, fields, models
from odoo.fields import Domain

OPERATORS = {"=": operator.eq, ">": operator.gt, ">=": operator.ge, "<": operator.lt, "<=": operator.le}
LEVELS = [("beginner", "Beginner"), ("intermediate", "Intermediate"), ("advanced", "Advanced")]


class CourseCourse(models.Model):
    _name = "course.course"
    _description = "Course"
    _rec_names_search = ["code", "name"]

    name = fields.Char(required=True)
    code = fields.Char(required=True)
    level = fields.Selection(LEVELS, required=True, default="beginner")
    seat_count = fields.Integer(default=10)
    enrollment_ids = fields.One2many("course.enrollment", "course_id", string="Enrollments")
    seats_left = fields.Integer(compute="_compute_seats_left", search="_search_seats_left")

    _code_unique = models.Constraint("UNIQUE(code)", "A course code must be unique.")

    @api.depends("code", "name")
    def _compute_display_name(self):
        for course in self:
            course.display_name = f"[{course.code}] {course.name}"

    @api.depends("seat_count", "enrollment_ids")
    def _compute_seats_left(self):
        for course in self:
            course.seats_left = course.seat_count - len(course.enrollment_ids)

    def _search_seats_left(self, operator, value):
        if operator not in OPERATORS:
            return NotImplemented
        compare = OPERATORS[operator]
        counts = dict(self.env["course.enrollment"]._read_group([], ["course_id"], ["__count"]))
        courses = self.search_fetch([], ["seat_count"])
        return Domain("id", "in", [c.id for c in courses if compare(c.seat_count - counts.get(c, 0), value)])

    @api.model
    def get_enrollment_stats(self):
        stats = {key: 0 for key, _label in LEVELS}
        for level, count in self.env["course.enrollment"]._read_group([], ["course_id.level"], ["__count"]):
            stats[level] = count
        return stats
