from odoo import api, fields, models


class DeliveryNote(models.Model):
    _name = "delivery.note"
    _description = "Delivery Note"

    name = fields.Char(required=True)
    partner_id = fields.Many2one("res.partner", "Customer", required=True)
    date = fields.Date(default=fields.Date.context_today)
    line_ids = fields.One2many("delivery.note.line", "note_id", string="Lines")
    total_quantity = fields.Float(compute="_compute_total_quantity", store=True)

    @api.depends("line_ids.quantity")
    def _compute_total_quantity(self):
        for note in self:
            note.total_quantity = sum(note.line_ids.mapped("quantity"))
