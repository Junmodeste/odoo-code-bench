import re

from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestDeliveryNote(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.customer = cls.env["res.partner"].create({"name": "Boutique Adjamé"})
        cls.note = cls.env["delivery.note"].create({
            "name": "DN-0042",
            "partner_id": cls.customer.id,
            "line_ids": [
                (0, 0, {"product_name": "Rice bag 25kg", "quantity": 4}),
                (0, 0, {"product_name": "Palm oil 5L", "quantity": 3}),
            ],
        })
        cls.other = cls.env["delivery.note"].create({
            "name": "DN-0043",
            "partner_id": cls.customer.id,
            "line_ids": [(0, 0, {"product_name": "Sugar 1kg"})],
        })

    def _html(self, notes):
        html, _type = self.env["ir.actions.report"]._render_qweb_html(
            "delivery_note.action_report_delivery_note", notes.ids
        )
        return re.sub(r"\s+", " ", html.decode())

    def test_model(self):
        self.assertEqual(self.note.total_quantity, 7)
        self.assertTrue(self.env["delivery.note"]._fields["total_quantity"].store)
        self.assertEqual(self.other.total_quantity, 1)
        self.assertTrue(self.note.date)
        lines = self.note.line_ids
        self.note.unlink()
        self.assertFalse(lines.exists())

    def test_report_action(self):
        action = self.env.ref("delivery_note.action_report_delivery_note")
        self.assertEqual(action.model, "delivery.note")
        self.assertEqual(action.report_type, "qweb-pdf")
        self.assertEqual(action.report_name, "delivery_note.report_delivery_note")
        self.assertEqual(action.binding_model_id.model, "delivery.note")

    def test_report_content(self):
        html = self._html(self.note)
        for text in ("DN-0042", "Boutique Adjam", "Rice bag 25kg", "Palm oil 5L"):
            self.assertIn(text, html)
        self.assertRegex(html, r"Total quantity:\s*(<[^>]+>\s*)*7")

    def test_report_external_layout(self):
        html = self._html(self.note)
        self.assertIn(self.env.company.name, html)
        self.assertIn("article", html)

    def test_one_page_per_note(self):
        html = self._html(self.note | self.other)
        self.assertIn("DN-0042", html)
        self.assertIn("DN-0043", html)
        self.assertIn("Sugar 1kg", html)
        self.assertGreaterEqual(html.count('class="article'), 2)

    def test_internal_user(self):
        user = new_test_user(self.env, login="ocb_delivery", groups="base.group_user")
        self.env.invalidate_all()
        note = self.env["delivery.note"].with_user(user).create({
            "name": "DN-U", "partner_id": self.customer.id, "line_ids": [(0, 0, {"product_name": "Salt"})],
        })
        self.assertEqual(note.total_quantity, 1)
        self.assertTrue(self.env["ir.ui.menu"].search([("name", "=", "Delivery Notes")]))
