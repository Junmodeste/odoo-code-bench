from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestCompanyExpense(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_a = cls.env.company
        cls.company_b = cls.env["res.company"].create({"name": "OCB Company B"})
        cls.supplier = cls.env["res.partner"].create({"name": "Shared supplier"})
        cls.supplier_b = cls.env["res.partner"].create({"name": "Supplier of B", "company_id": cls.company_b.id})
        Expense = cls.env["company.expense"].sudo()
        cls.expense_a1 = Expense.create({
            "name": "Fuel A", "amount": 100.0, "partner_id": cls.supplier.id, "company_id": cls.company_a.id,
        })
        cls.expense_a2 = Expense.create({
            "name": "Paper A", "amount": 50.5, "partner_id": cls.supplier.id, "company_id": cls.company_a.id,
        })
        cls.expense_b = Expense.create({
            "name": "Rent B", "amount": 700.0, "partner_id": cls.supplier_b.id, "company_id": cls.company_b.id,
        })
        # The user may work in both companies; the companies selected in the context decide what is visible.
        cls.user = new_test_user(
            cls.env, login="ocb_expense", groups="base.group_user",
            company_id=cls.company_a.id, company_ids=[(6, 0, (cls.company_a | cls.company_b).ids)],
        )

    def _as_user(self, *companies):
        self.env.invalidate_all()
        return self.env["company.expense"].with_user(self.user).with_context(
            allowed_company_ids=[company.id for company in companies],
        )

    def test_defaults(self):
        expense = self.env["company.expense"].create({"name": "Taxi", "amount": 12.0, "partner_id": self.supplier.id})
        self.assertEqual(expense.company_id, self.env.company)
        self.assertEqual(expense.currency_id, self.env.company.currency_id)
        self.assertTrue(expense.date)
        self.assertEqual(self.expense_b.currency_id, self.company_b.currency_id)
        self.assertEqual(self.env["company.expense"]._fields["amount"].type, "monetary")

    def test_amount_positive(self):
        for amount in (0.0, -5.0):
            with self.assertRaises(ValidationError):
                self.env["company.expense"].create({"name": "Bad", "amount": amount, "partner_id": self.supplier.id})
        with self.assertRaises(ValidationError):
            self.expense_a1.amount = -1.0

    def test_company_consistency(self):
        with self.assertRaises(UserError):
            self.env["company.expense"].create({
                "name": "Wrong supplier", "amount": 10.0,
                "partner_id": self.supplier_b.id, "company_id": self.company_a.id,
            })
        with self.assertRaises(UserError):
            self.expense_a1.partner_id = self.supplier_b
        # A supplier without company can be used everywhere.
        expense = self.env["company.expense"].sudo().create({
            "name": "Shared", "amount": 10.0, "partner_id": self.supplier.id, "company_id": self.company_b.id,
        })
        self.assertEqual(expense.partner_id, self.supplier)

    def test_record_rule(self):
        mine = self.expense_a1 | self.expense_a2
        self.assertEqual(self._as_user(self.company_a).search([]), mine)
        self.assertEqual(self._as_user(self.company_b).search([]), self.expense_b)
        self.assertEqual(self._as_user(self.company_a, self.company_b).search([]), mine | self.expense_b)
        self.assertEqual(self._as_user(self.company_a).search_count([("name", "=", "Rent B")]), 0)

    def test_totals(self):
        self.assertEqual(self._as_user(self.company_a).get_totals(), {self.company_a.id: 150.5})
        self.assertEqual(
            self._as_user(self.company_a, self.company_b).get_totals(),
            {self.company_a.id: 150.5, self.company_b.id: 700.0},
        )

    def test_report(self):
        report = self.env["ir.actions.report"].search([
            ("model", "=", "company.expense"),
            ("report_type", "=", "qweb-pdf"),
            ("report_name", "=", "company_expense.report_company_expense"),
        ])
        self.assertEqual(len(report), 1)
        self.assertTrue(report.binding_model_id)
        html, _report_type = self.env["ir.actions.report"]._render_qweb_html(report.id, self.expense_b.ids)
        html = html.decode() if isinstance(html, bytes) else html
        self.assertIn("Rent B", html)
        self.assertIn("Supplier of B", html)
        self.assertIn("OCB Company B", html)  # the external layout of the expense's company

    def test_views_and_access(self):
        self.assertTrue(self.env["ir.ui.menu"].search([("name", "=", "Company Expenses")]))
        Expense = self._as_user(self.company_a)
        expense = Expense.create({"name": "Lunch", "amount": 8.0, "partner_id": self.supplier.id})
        self.assertEqual(expense.company_id, self.company_a)
        expense.amount = 9.0
        expense.unlink()
