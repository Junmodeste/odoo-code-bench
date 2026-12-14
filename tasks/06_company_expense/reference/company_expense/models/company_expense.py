from odoo import api, fields, models
from odoo.exceptions import ValidationError


class CompanyExpense(models.Model):
    _name = "company.expense"
    _description = "Company Expense"
    _check_company_auto = True

    name = fields.Char(string="Description", required=True)
    date = fields.Date(required=True, default=fields.Date.context_today)
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)
    currency_id = fields.Many2one(related="company_id.currency_id")
    amount = fields.Monetary(currency_field="currency_id")
    partner_id = fields.Many2one("res.partner", string="Supplier", required=True, check_company=True)

    @api.constrains("amount")
    def _check_amount(self):
        for expense in self:
            if expense.amount <= 0:
                raise ValidationError(self.env._("The amount of an expense must be strictly positive."))

    @api.model
    def get_totals(self):
        """Return {company id: sum of the amounts} for the expenses the current user can see."""
        return {company.id: total for company, total in self._read_group([], ["company_id"], ["amount:sum"])}
