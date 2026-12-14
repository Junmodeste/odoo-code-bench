from odoo.tests import Form, TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestPartnerTagWizard(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.vip = cls.env["res.partner.category"].create({"name": "VIP"})
        cls.old = cls.env["res.partner.category"].create({"name": "Old tag"})
        cls.partners = cls.env["res.partner"].create([
            {"name": "Aïcha", "category_id": [(6, 0, cls.old.ids)]},
            {"name": "Yao"},
        ])
        cls.other = cls.env["res.partner"].create({"name": "Not selected"})

    def _context(self):
        return {"active_model": "res.partner", "active_ids": self.partners.ids, "active_id": self.partners[0].id}

    def test_default_partners(self):
        wizard = self.env["partner.tag.wizard"].with_context(**self._context()).create({"category_id": self.vip.id})
        self.assertEqual(wizard.partner_ids, self.partners)
        self.assertTrue(self.env["partner.tag.wizard"]._transient)

    def test_apply(self):
        wizard = self.env["partner.tag.wizard"].with_context(**self._context()).create({"category_id": self.vip.id})
        action = wizard.action_apply()
        self.assertEqual(action.get("type"), "ir.actions.act_window_close")
        for partner in self.partners:
            self.assertIn(self.vip, partner.category_id)
        self.assertIn(self.old, self.partners[0].category_id)
        self.assertNotIn(self.vip, self.other.category_id)

    def test_action_binding(self):
        action = self.env.ref("partner_tag_wizard.action_partner_tag_wizard")
        self.assertEqual(action.res_model, "partner.tag.wizard")
        self.assertEqual(action.binding_model_id.model, "res.partner")
        self.assertEqual(action.target, "new")

    def test_form_as_internal_user(self):
        user = new_test_user(self.env, login="ocb_wizard", groups="base.group_user,base.group_partner_manager")
        env = self.env(user=user)
        self.env.invalidate_all()
        with Form(env["partner.tag.wizard"].with_context(**self._context())) as form:
            form.category_id = self.vip.with_env(env)
        form.record.action_apply()
        self.assertIn(self.vip, self.partners[1].category_id)
        arch = env["partner.tag.wizard"].get_views([(False, "form")])["views"]["form"]["arch"]
        self.assertIn('name="action_apply"', arch)
