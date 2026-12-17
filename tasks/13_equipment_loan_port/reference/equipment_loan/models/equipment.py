from odoo import api, fields, models
from odoo.exceptions import UserError


class EquipmentItem(models.Model):
    _name = "equipment.item"
    _description = "Equipment Item"
    _order = "code"
    _rec_names_search = ["code", "name"]

    name = fields.Char(required=True)
    code = fields.Char(required=True)
    loan_ids = fields.One2many("equipment.loan", "item_id", string="Loans")

    _code_unique = models.Constraint("unique(code)", "The equipment code must be unique.")

    @api.depends("code", "name")
    def _compute_display_name(self):
        for item in self:
            item.display_name = f"[{item.code}] {item.name}"


class EquipmentLoan(models.Model):
    _name = "equipment.loan"
    _description = "Equipment Loan"
    _order = "date_start desc, id desc"

    name = fields.Char(readonly=True, copy=False, default="/")
    item_id = fields.Many2one("equipment.item", required=True, ondelete="restrict")
    partner_id = fields.Many2one("res.partner", string="Borrower", required=True)
    date_start = fields.Date(default=fields.Date.context_today, required=True)
    date_due = fields.Date(required=True)
    state = fields.Selection(
        [("draft", "Draft"), ("ongoing", "Ongoing"), ("late", "Late"), ("returned", "Returned")],
        default="draft",
        required=True,
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "/") == "/":
                vals["name"] = self.env["ir.sequence"].next_by_code("equipment.loan") or "/"
        return super().create(vals_list)

    def action_start(self):
        if any(loan.state != "draft" for loan in self):
            raise UserError(self.env._("Only draft loans can be started."))
        self.write({"state": "ongoing"})

    def action_return(self):
        if any(loan.state not in ("ongoing", "late") for loan in self):
            raise UserError(self.env._("Only ongoing or late loans can be returned."))
        self.write({"state": "returned"})

    @api.model
    def _cron_mark_late(self):
        late = self.search([("state", "=", "ongoing"), ("date_due", "<", fields.Date.context_today(self))])
        late.write({"state": "late"})

    @api.model
    def get_open_loan_counts(self):
        groups = self._read_group([("state", "in", ("ongoing", "late"))], ["partner_id"], ["__count"])
        return {partner.id: count for partner, count in groups}
