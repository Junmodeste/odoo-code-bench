Create an addon named `library_overdue` (depends on `mail`) that follows up late book loans.

1. Model `library.loan` (description "Book Loan") with a chatter and activities (`mail.thread`, `mail.activity.mixin`):
   - `book_name` (Char, required), `partner_id` (Many2one to `res.partner`, "Borrower", required)
   - `user_id` (Many2one to `res.users`, "Responsible", default: the current user)
   - `due_date` (Date, required)
   - `state` (Selection `ongoing` / `overdue` / `returned`, required, default `ongoing`)
2. Method `_cron_mark_overdue()`: every ongoing loan whose due date is before today becomes `overdue`, and gets
   one "To-Do" activity (`mail.mail_activity_data_todo`) for its responsible, with the summary `Overdue loan` and
   the due date of today. Running it again must not create a second activity for the same loan.
3. A scheduled action with the XML id `library_overdue.ir_cron_mark_overdue`, run every day, calling
   `model._cron_mark_overdue()` on `library.loan`.
4. Method `action_return()`: the loan becomes `returned` and its open activities are marked as done.
   Returning a loan that is already returned raises a `UserError`.
5. A form view with a "Return" button, the state as a status bar and the chatter; a list view; a window action and
   a top-level menu "Loans". Access rights: internal users (`base.group_user`) have full access.
