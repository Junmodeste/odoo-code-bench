from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestEventBudget(TransactionCase):
    def _budget(self):
        return self.env["event.budget"].create({
            "name": "Gala",
            "line_ids": [
                (0, 0, {"name": "Venue", "quantity": 1, "unit_price": 1000}),
                (0, 0, {"name": "Meals", "quantity": 50, "unit_price": 20}),
            ],
        })

    def test_compute(self):
        budget = self._budget()
        self.assertEqual(budget.line_ids.mapped("amount"), [1000, 1000])
        self.assertEqual(budget.total, 2000)
        self.assertEqual(budget.line_count, 2)
        self.assertEqual(self.env["event.budget.line"].new({"name": "x"}).quantity, 1)

    def test_stored(self):
        fields = self.env["event.budget"]._fields
        self.assertTrue(fields["total"].store)
        self.assertFalse(fields["line_count"].store)
        self.assertTrue(self.env["event.budget.line"]._fields["amount"].store)
        budget = self._budget()
        self.env.flush_all()
        self.assertIn(budget, self.env["event.budget"].search([("total", ">", 1500)]))

    def test_recompute(self):
        budget = self._budget()
        budget.line_ids[1].quantity = 10
        self.assertEqual(budget.total, 1200)
        budget.write({"line_ids": [(0, 0, {"name": "Music", "unit_price": 300})]})
        self.assertEqual(budget.total, 1500)
        budget.line_ids[0].unlink()
        self.assertEqual(budget.total, 500)
        self.assertEqual(budget.line_count, 2)

    def test_cascade(self):
        budget = self._budget()
        lines = budget.line_ids
        budget.unlink()
        self.assertFalse(lines.exists())

    def test_views_and_access(self):
        form = self.env["event.budget"].get_views([(False, "form")])["views"]["form"]["arch"]
        for name in ("name", "line_ids", "total", "quantity", "unit_price", "amount"):
            self.assertIn(f'name="{name}"', form)
        self.assertTrue(self.env["ir.ui.menu"].search([("name", "=", "Event Budgets")]))
        user = new_test_user(self.env, login="ocb_budget", groups="base.group_user")
        self.env.invalidate_all()
        budget = self.env["event.budget"].with_user(user).create({"name": "Mine"})
        budget.write({"line_ids": [(0, 0, {"name": "A", "unit_price": 5})]})
        self.assertEqual(budget.total, 5)
        budget.unlink()
