from odoo import fields, models
from odoo.exceptions import UserError


class LibraryLoan(models.Model):
    _name = "library.loan"
    _description = "Book Loan"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    book_name = fields.Char(required=True)
    partner_id = fields.Many2one("res.partner", "Borrower", required=True)
    user_id = fields.Many2one("res.users", "Responsible", default=lambda self: self.env.user)
    due_date = fields.Date(required=True)
    state = fields.Selection(
        [("ongoing", "Ongoing"), ("overdue", "Overdue"), ("returned", "Returned")],
        required=True,
        default="ongoing",
        tracking=True,
    )

    def action_return(self):
        if any(loan.state == "returned" for loan in self):
            raise UserError(self.env._("This loan is already returned."))
        self.state = "returned"
        self.activity_ids.action_feedback()
        return True

    def _cron_mark_overdue(self):
        today = fields.Date.context_today(self)
        late = self.search([("state", "=", "ongoing"), ("due_date", "<", today)])
        late.state = "overdue"
        for loan in late:
            loan.activity_schedule(
                "mail.mail_activity_data_todo",
                date_deadline=today,
                summary=self.env._("Overdue loan"),
                user_id=loan.user_id.id or self.env.uid,
            )
