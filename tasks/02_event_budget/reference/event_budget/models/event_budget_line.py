from odoo import api, fields, models


class EventBudgetLine(models.Model):
    _name = "event.budget.line"
    _description = "Event Budget Line"

    budget_id = fields.Many2one("event.budget", required=True, index=True, ondelete="cascade")
    name = fields.Char(required=True)
    quantity = fields.Float(default=1)
    unit_price = fields.Float()
    amount = fields.Float(compute="_compute_amount", store=True)

    @api.depends("quantity", "unit_price")
    def _compute_amount(self):
        for line in self:
            line.amount = line.quantity * line.unit_price
