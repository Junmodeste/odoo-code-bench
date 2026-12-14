from odoo import api, fields, models
from odoo.exceptions import ValidationError


class CourseEnrollment(models.Model):
    _name = "course.enrollment"
    _description = "Course Enrollment"

    course_id = fields.Many2one("course.course", required=True, index=True, ondelete="cascade")
    partner_id = fields.Many2one("res.partner", "Student", required=True, index=True)

    _course_partner_unique = models.Constraint(
        "UNIQUE(course_id, partner_id)", "A student cannot be enrolled twice in the same course."
    )

    @api.constrains("course_id")
    def _check_seats(self):
        for course in self.course_id:
            if len(course.enrollment_ids) > course.seat_count:
                raise ValidationError(self.env._("The course %s is full.", course.display_name))
