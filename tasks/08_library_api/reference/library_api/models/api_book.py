from odoo import fields, models
from odoo.exceptions import UserError


class ApiBook(models.Model):
    _name = "api.book"
    _description = "API Book"

    name = fields.Char(required=True)
    isbn = fields.Char()
    available = fields.Boolean(default=True)
    note = fields.Text()

    def _action_borrow(self):
        if not all(self.mapped("available")):
            raise UserError(self.env._("This book is already borrowed."))
        self.available = False
