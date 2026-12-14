from odoo import api, fields, models


class PartnerTagWizard(models.TransientModel):
    _name = "partner.tag.wizard"
    _description = "Add a Tag to Contacts"

    category_id = fields.Many2one("res.partner.category", "Tag", required=True)
    partner_ids = fields.Many2many("res.partner", string="Contacts", default=lambda self: self._default_partners())

    @api.model
    def _default_partners(self):
        if self.env.context.get("active_model") != "res.partner":
            return self.env["res.partner"]
        return self.env["res.partner"].browse(self.env.context.get("active_ids", []))

    def action_apply(self):
        for wizard in self:
            wizard.partner_ids.write({"category_id": [(4, wizard.category_id.id)]})
        return {"type": "ir.actions.act_window_close"}
