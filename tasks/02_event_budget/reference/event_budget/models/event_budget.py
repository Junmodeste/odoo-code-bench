from odoo import api, fields, models


class EventBudget(models.Model):
    _name = "event.budget"
    _description = "Event Budget"

    name = fields.Char(required=True)
    line_ids = fields.One2many("event.budget.line", "budget_id", string="Lines")
    total = fields.Float(compute="_compute_total", store=True)
    line_count = fields.Integer(compute="_compute_total")

    @api.depends("line_ids.amount")
    def _compute_total(self):
        for budget in self:
            budget.total = sum(budget.line_ids.mapped("amount"))
            budget.line_count = len(budget.line_ids)


class EventBudgetLine(models.Model):
    _name = "event.budget.line"
    _description = "Event Budget Line"

    budget_id = fields.Many2one("event.budget", required=True, ondelete="cascade")
    name = fields.Char(required=True)
    quantity = fields.Float(default=1)
    unit_price = fields.Float()
    amount = fields.Float(compute="_compute_amount", store=True)

    @api.depends("quantity", "unit_price")
    def _compute_amount(self):
        for line in self:
            line.amount = line.quantity * line.unit_price
