Create an addon named `course_catalog` (depends on `base` only) for a training centre. Use the current Odoo 19 ORM API.

1. Model `course.course` (description "Course"):
   - `name` (Char, required), `code` (Char, required, unique: a duplicate code must fail when saved)
   - `level` (Selection `beginner` / `intermediate` / `advanced`, required, default `beginner`)
   - `seat_count` (Integer, default 10)
   - `enrollment_ids` (One2many to `course.enrollment`, inverse `course_id`)
   - `seats_left` (Integer, computed, **not stored**): `seat_count` minus the number of enrollments.
     It must be usable in search domains with the operators `=`, `>`, `>=`, `<` and `<=`
     (for example `[("seats_left", ">", 0)]` returns the courses that still have seats).
   - The display name of a course is `[CODE] Name` (for example `[PY101] Python basics`), and searching a course
     by name (in a many2one field, through `name_search`) also matches its code.
2. Model `course.enrollment` (description "Course Enrollment"): `course_id` (Many2one, required, deleted with the
   course) and `partner_id` (Many2one to `res.partner`, "Student", required).
   - A student cannot be enrolled twice in the same course (must fail when saved).
   - A course cannot have more enrollments than seats: saving one more must raise a `ValidationError`.
3. A model method `course.course.get_enrollment_stats()` (callable on an empty recordset) returns a dict
   `{level: number_of_enrollments}` over all courses, with every level present (0 when no enrollment).
   It must compute the counts in the database (one grouped query), not by reading every enrollment.
4. Access rights: internal users (`base.group_user`) have full access to both models.
