from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestPartnerLoyalty(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Awa"})

    def test_defaults_and_levels(self):
        self.assertEqual(self.partner.loyalty_points, 0)
        self.assertEqual(self.partner.loyalty_level, "bronze")
        for points, level in ((99, "bronze"), (100, "silver"), (499, "silver"), (500, "gold")):
            self.partner.loyalty_points = points
            self.assertEqual(self.partner.loyalty_level, level, points)
        self.assertTrue(self.env["res.partner"]._fields["loyalty_level"].store)

    def test_level_is_searchable(self):
        self.partner.loyalty_points = 600
        self.env.flush_all()
        self.assertIn(self.partner, self.env["res.partner"].search([("loyalty_level", "=", "gold")]))

    def test_negative_points(self):
        with self.assertRaises(ValidationError):
            self.partner.loyalty_points = -5
            self.env.flush_all()

    def test_add_points(self):
        other = self.env["res.partner"].create({"name": "Koffi", "loyalty_points": 90})
        (self.partner | other).action_add_points(20)
        self.assertEqual(self.partner.loyalty_points, 20)
        self.assertEqual(other.loyalty_points, 110)
        self.assertEqual(other.loyalty_level, "silver")
        for bad in (0, -3):
            with self.assertRaises(UserError):
                self.partner.action_add_points(bad)
        self.assertEqual(self.partner.loyalty_points, 20)

    def test_form_view(self):
        arch = self.env["res.partner"].get_views([(self.env.ref("base.view_partner_form").id, "form")])
        arch = arch["views"]["form"]["arch"]
        self.assertIn('name="loyalty_points"', arch)
        self.assertIn('name="loyalty_level"', arch)
