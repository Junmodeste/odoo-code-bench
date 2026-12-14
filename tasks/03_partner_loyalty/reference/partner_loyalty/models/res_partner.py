from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class ResPartner(models.Model):
    _inherit = "res.partner"

    loyalty_points = fields.Integer("Loyalty Points", default=0)
    loyalty_level = fields.Selection(
        [("bronze", "Bronze"), ("silver", "Silver"), ("gold", "Gold")],
        compute="_compute_loyalty_level",
        store=True,
    )

    @api.depends("loyalty_points")
    def _compute_loyalty_level(self):
        for partner in self:
            points = partner.loyalty_points
            partner.loyalty_level = "gold" if points >= 500 else "silver" if points >= 100 else "bronze"

    @api.constrains("loyalty_points")
    def _check_loyalty_points(self):
        if any(partner.loyalty_points < 0 for partner in self):
            raise ValidationError(self.env._("Loyalty points cannot be negative."))

    def action_add_points(self, points):
        if not isinstance(points, int) or isinstance(points, bool) or points <= 0:
            raise UserError(self.env._("Points must be a positive integer."))
        for partner in self:
            partner.loyalty_points += points
        return True
