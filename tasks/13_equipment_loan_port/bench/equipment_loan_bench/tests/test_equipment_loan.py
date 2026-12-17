from datetime import timedelta

from lxml import etree

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, new_test_user, tagged
from odoo.tools import mute_logger


@tagged("post_install", "-at_install")
class TestEquipmentLoan(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user = new_test_user(cls.env, login="ocb_loan_user", groups="base.group_user")
        cls.today = fields.Date.context_today(cls.env["equipment.loan"])
        cls.alice = cls.env["res.partner"].create({"name": "Alice"})
        cls.bob = cls.env["res.partner"].create({"name": "Bob"})
        Item = cls.env["equipment.item"].with_user(cls.user)
        cls.drill = Item.create({"name": "Drill", "code": "EQ-001"})
        cls.ladder = Item.create({"name": "Ladder", "code": "EQ-002"})
        cls.Loan = cls.env["equipment.loan"].with_user(cls.user)

    def _loan(self, partner=None, due_days=7, **vals):
        return self.Loan.create(
            {
                "item_id": self.drill.id,
                "partner_id": (partner or self.alice).id,
                "date_due": self.today + timedelta(days=due_days),
                **vals,
            }
        )

    def test_display_name(self):
        self.assertEqual(self.drill.display_name, "[EQ-001] Drill")
        self.assertEqual(self.ladder.with_user(self.user).display_name, "[EQ-002] Ladder")

    def test_name_search_by_code_and_name(self):
        Item = self.env["equipment.item"].with_user(self.user)
        by_code = {item_id for item_id, _name in Item.name_search("EQ-00")}
        self.assertEqual(by_code, {self.drill.id, self.ladder.id})
        self.assertEqual(Item.name_search("EQ-002"), [(self.ladder.id, "[EQ-002] Ladder")])
        self.assertEqual([item_id for item_id, _name in Item.name_search("Drill")], [self.drill.id])

    def test_code_unique(self):
        with self.assertRaises(Exception), mute_logger("odoo.sql_db"):
            self.env["equipment.item"].with_user(self.user).create({"name": "Other drill", "code": "EQ-001"})
            self.env.flush_all()

    def test_loan_numbering(self):
        single = self._loan()
        batch = self.Loan.create(
            [
                {"item_id": self.drill.id, "partner_id": self.alice.id, "date_due": self.today},
                {"item_id": self.ladder.id, "partner_id": self.bob.id, "date_due": self.today},
            ]
        )
        names = (single | batch).mapped("name")
        self.assertEqual(len(set(names)), 3, names)
        for name in names:
            self.assertTrue(name.startswith("LOAN/"), name)
        self.assertEqual(self._loan(name="MANUAL").name, "MANUAL")

    def test_workflow(self):
        loan = self._loan()
        self.assertEqual(loan.state, "draft")
        with self.assertRaises(UserError):
            loan.action_return()
        loan.action_start()
        self.assertEqual(loan.state, "ongoing")
        with self.assertRaises(UserError):
            loan.action_start()
        loan.action_return()
        self.assertEqual(loan.state, "returned")

    def test_cron_marks_late_loans(self):
        overdue = self._loan(due_days=-1)
        on_time = self._loan(due_days=1)
        draft = self._loan(due_days=-1)
        (overdue | on_time).action_start()
        cron = self.env.ref("equipment_loan.ir_cron_mark_late")
        self.assertEqual(cron.model_id.model, "equipment.loan")
        cron.ir_actions_server_id.run()
        self.assertEqual((overdue | on_time | draft).mapped("state"), ["late", "ongoing", "draft"])

    def test_open_loan_counts(self):
        ongoing, late, draft, returned = (self._loan(partner) for partner in (self.alice, self.alice, self.bob, self.bob))
        (ongoing | late | returned).action_start()
        late.state = "late"
        returned.action_return()
        self.assertEqual(self.Loan.get_open_loan_counts(), {self.alice.id: 2})
        draft.action_start()
        self.assertEqual(self.Loan.get_open_loan_counts(), {self.alice.id: 2, self.bob.id: 1})

    def test_views_and_actions(self):
        for model in ("equipment.item", "equipment.loan"):
            views = self.env[model].with_user(self.user).get_views([(False, "list"), (False, "form")])["views"]
            self.assertEqual(etree.fromstring(views["list"]["arch"]).tag, "list")
        form = etree.fromstring(
            self.env["equipment.loan"].with_user(self.user).get_views([(False, "form")])["views"]["form"]["arch"]
        )
        for button in ("action_start", "action_return"):
            nodes = form.xpath(f"//button[@name='{button}']")
            self.assertEqual(len(nodes), 1, button)
            self.assertTrue(nodes[0].get("invisible"), f"{button} must be hidden depending on the state")
        for field in ("item_id", "partner_id"):
            nodes = form.xpath(f"//field[@name='{field}']")
            self.assertTrue(nodes and nodes[0].get("readonly"), f"{field} must be read-only outside draft")
        for xmlid in ("equipment_loan.equipment_item_action", "equipment_loan.equipment_loan_action"):
            modes = self.env.ref(xmlid).view_mode.split(",")
            self.assertEqual(modes[:2], ["list", "form"], xmlid)
