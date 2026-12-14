import re

from odoo.exceptions import UserError
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestRepairTicket(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.customer = cls.env["res.partner"].create({"name": "Moussa"})

    def _ticket(self):
        return self.env["repair.ticket"].create({"partner_id": self.customer.id, "description": "Broken screen"})

    def test_reference_numbers(self):  # not "test_sequence": Odoo's loader sorts tests by that attribute
        first, second = self._ticket(), self._ticket()
        self.assertRegex(first.name, r"^RT/\d{4}$")
        self.assertRegex(second.name, r"^RT/\d{4}$")
        number = int(re.search(r"\d{4}", first.name).group())
        self.assertEqual(second.name, "RT/%04d" % (number + 1))
        self.assertTrue(self.env["ir.sequence"].search([("code", "=", "repair.ticket")]))

    def test_happy_path(self):
        ticket = self._ticket()
        self.assertEqual(ticket.state, "new")
        ticket.action_start()
        self.assertEqual(ticket.state, "in_progress")
        ticket.action_done()
        self.assertEqual(ticket.state, "done")

    def test_cancel(self):
        for start in (False, True):
            ticket = self._ticket()
            if start:
                ticket.action_start()
            ticket.action_cancel()
            self.assertEqual(ticket.state, "cancelled")

    def test_invalid_transitions(self):
        ticket = self._ticket()
        with self.assertRaises(UserError):
            ticket.action_done()
        self.assertEqual(ticket.state, "new")
        ticket.action_start()
        ticket.action_done()
        for method in ("action_start", "action_cancel", "action_done"):
            with self.assertRaises(UserError):
                getattr(ticket, method)()
        self.assertEqual(ticket.state, "done")

    def test_tracking(self):
        ticket = self._ticket()
        self.assertTrue(self.env["repair.ticket"]._fields["state"].tracking)
        # Tracking is written at commit time and skips changes made in the creating transaction:
        # run the pre-commit hooks once after the creation, then after the change.
        self.env.flush_all()
        self.env.cr.precommit.run()
        ticket.action_start()
        self.env.flush_all()
        self.env.cr.precommit.run()
        values = self.env["mail.tracking.value"].search([
            ("mail_message_id.model", "=", "repair.ticket"),
            ("mail_message_id.res_id", "=", ticket.id),
            ("field_id.name", "=", "state"),
        ])
        self.assertTrue(values)

    def test_views_and_access(self):
        form = self.env["repair.ticket"].get_views([(False, "form")])["views"]["form"]["arch"]
        for method in ("action_start", "action_done", "action_cancel"):
            self.assertIn(f'name="{method}"', form)
        self.assertIn("chatter", form)
        self.assertTrue(self.env["ir.ui.menu"].search([("name", "=", "Repairs")]))
        user = new_test_user(self.env, login="ocb_repair", groups="base.group_user")
        self.env.invalidate_all()
        ticket = self.env["repair.ticket"].with_user(user).create({"partner_id": self.customer.id})
        ticket.action_start()
        self.assertEqual(ticket.state, "in_progress")
