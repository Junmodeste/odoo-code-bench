from odoo import api, fields, models


class EventBudget(models.Model):
    _name = "event.budget"
    _description = "Event Budget"

    name = fields.Char(required=True)
    line_ids = fields.One2many("event.budget.line", "budget_id", string="Lines")
    total = fields.Float(compute="_compute_total", store=True)
    line_count = fields.Integer(compute="_compute_line_count")

    @api.depends("line_ids.amount")
    def _compute_total(self):
        for budget in self:
            budget.total = sum(budget.line_ids.mapped("amount"))

    @api.depends("line_ids")
    def _compute_line_count(self):
        for budget in self:
            budget.line_count = len(budget.line_ids)
