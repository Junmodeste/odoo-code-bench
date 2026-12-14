from datetime import timedelta

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestLibraryOverdue(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.today = fields.Date.context_today(cls.env["library.loan"])
        cls.librarian = new_test_user(cls.env, login="ocb_librarian", groups="base.group_user")
        cls.borrower = cls.env["res.partner"].create({"name": "Kouadio"})
        Loan = cls.env["library.loan"]
        cls.late = Loan.create({"book_name": "Things Fall Apart", "partner_id": cls.borrower.id,
                                "user_id": cls.librarian.id, "due_date": cls.today - timedelta(days=3)})
        cls.due_today = Loan.create({"book_name": "Half of a Yellow Sun", "partner_id": cls.borrower.id,
                                     "user_id": cls.librarian.id, "due_date": cls.today})
        cls.future = Loan.create({"book_name": "Ake", "partner_id": cls.borrower.id,
                                  "user_id": cls.librarian.id, "due_date": cls.today + timedelta(days=7)})
        cls.todo = cls.env.ref("mail.mail_activity_data_todo")

    def _activities(self, loan):
        return self.env["mail.activity"].search([("res_model", "=", "library.loan"), ("res_id", "=", loan.id)])

    def test_defaults(self):
        loan = self.env["library.loan"].create({"book_name": "X", "partner_id": self.borrower.id,
                                                "due_date": self.today})
        self.assertEqual(loan.state, "ongoing")
        self.assertEqual(loan.user_id, self.env.user)

    def test_cron_marks_overdue(self):
        self.env["library.loan"]._cron_mark_overdue()
        self.assertEqual(self.late.state, "overdue")
        self.assertEqual(self.due_today.state, "ongoing")
        self.assertEqual(self.future.state, "ongoing")
        activity = self._activities(self.late)
        self.assertEqual(len(activity), 1)
        self.assertEqual(activity.activity_type_id, self.todo)
        self.assertEqual(activity.user_id, self.librarian)
        self.assertEqual(activity.summary, "Overdue loan")
        self.assertEqual(activity.date_deadline, self.today)
        self.assertFalse(self._activities(self.future))

    def test_cron_runs_twice(self):
        self.env["library.loan"]._cron_mark_overdue()
        self.env["library.loan"]._cron_mark_overdue()
        self.assertEqual(len(self._activities(self.late)), 1)

    def test_cron_record(self):
        cron = self.env.ref("library_overdue.ir_cron_mark_overdue")
        self.assertEqual(cron.model_id.model, "library.loan")
        self.assertEqual(cron.interval_type, "days")
        self.assertEqual(cron.interval_number, 1)
        self.assertIn("_cron_mark_overdue", cron.code)
        # Run the cron's server action in this transaction (method_direct_trigger uses the cron's own job flow).
        cron.ir_actions_server_id.run()
        self.assertEqual(self.late.state, "overdue")

    def test_return(self):
        self.env["library.loan"]._cron_mark_overdue()
        self.late.action_return()
        self.assertEqual(self.late.state, "returned")
        self.assertFalse(self._activities(self.late))
        done = self.env["mail.message"].search([
            ("model", "=", "library.loan"), ("res_id", "=", self.late.id), ("mail_activity_type_id", "=", self.todo.id),
        ])
        self.assertTrue(done)
        with self.assertRaises(UserError):
            self.late.action_return()

    def test_views_and_access(self):
        form = self.env["library.loan"].get_views([(False, "form")])["views"]["form"]["arch"]
        self.assertIn('name="action_return"', form)
        self.assertIn("chatter", form)
        self.assertTrue(self.env["ir.ui.menu"].search([("name", "=", "Loans")]))
        self.env.invalidate_all()
        loan = self.env["library.loan"].with_user(self.librarian).create(
            {"book_name": "Mine", "partner_id": self.borrower.id, "due_date": self.today}
        )
        loan.action_return()
        self.assertEqual(loan.state, "returned")
