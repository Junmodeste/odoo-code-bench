from odoo import fields, models


class DeliveryNoteLine(models.Model):
    _name = "delivery.note.line"
    _description = "Delivery Note Line"

    note_id = fields.Many2one("delivery.note", required=True, index=True, ondelete="cascade")
    product_name = fields.Char(required=True)
    quantity = fields.Float(default=1)
