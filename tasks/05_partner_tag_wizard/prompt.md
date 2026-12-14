Create an addon named `partner_tag_wizard` (depends on `base` only): a wizard that adds a tag to many contacts at once.

1. Transient model `partner.tag.wizard` (description "Add a Tag to Contacts"):
   - `category_id` (Many2one to `res.partner.category`, "Tag", required)
   - `partner_ids` (Many2many to `res.partner`, "Contacts"): by default, the contacts selected in the list,
     read from the context (`active_model` = `res.partner` and `active_ids`).
2. Method `action_apply()`: adds the tag to every contact of `partner_ids`, keeping the tags they already have,
   and returns an action that closes the wizard (`ir.actions.act_window_close`).
3. A form view with both fields and the buttons "Apply" (calls `action_apply`) and "Cancel".
4. A window action with the XML id `partner_tag_wizard.action_partner_tag_wizard`, opening the wizard in a dialog,
   available in the "Action" menu of the contacts list (bound to `res.partner`).
5. Access rights: internal users (`base.group_user`) can use the wizard.
