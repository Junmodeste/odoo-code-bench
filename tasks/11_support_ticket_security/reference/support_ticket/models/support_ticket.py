from odoo import fields, models


class SupportTicket(models.Model):
    _name = "support.ticket"
    _description = "Support Ticket"

    name = fields.Char(required=True)
    partner_id = fields.Many2one("res.partner", string="Customer")
    internal_note = fields.Text()
    state = fields.Selection([("open", "Open"), ("closed", "Closed")], default="open", required=True)

    def count_by_keyword(self, keyword):
        # ORM search: the keyword is a bound parameter and record rules apply to the current user.
        return self.search_count([("name", "ilike", keyword)])

    def action_close(self):
        # No sudo: write() checks the access rights and record rules of the current user.
        self.write({"state": "closed"})
        return True
