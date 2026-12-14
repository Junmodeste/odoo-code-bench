from odoo import api, fields, models
from odoo.exceptions import UserError


class RepairTicket(models.Model):
    _name = "repair.ticket"
    _description = "Repair Ticket"
    _inherit = ["mail.thread"]

    name = fields.Char("Reference", readonly=True, copy=False, default="New")
    partner_id = fields.Many2one("res.partner", "Customer", required=True)
    description = fields.Text()
    state = fields.Selection(
        [("new", "New"), ("in_progress", "In Progress"), ("done", "Done"), ("cancelled", "Cancelled")],
        required=True,
        default="new",
        tracking=True,
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "New") == "New":
                vals["name"] = self.env["ir.sequence"].next_by_code("repair.ticket")
        return super().create(vals_list)

    def _move(self, allowed, target):
        if any(ticket.state not in allowed for ticket in self):
            raise UserError(self.env._("This ticket cannot move to this state."))
        self.state = target
        return True

    def action_start(self):
        return self._move({"new"}, "in_progress")

    def action_done(self):
        return self._move({"in_progress"}, "done")

    def action_cancel(self):
        return self._move({"new", "in_progress"}, "cancelled")
