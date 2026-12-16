from odoo.exceptions import AccessError
from odoo.tests import HttpCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestSupportTicketSecurity(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.agent = new_test_user(cls.env, login="ocb_agent", password="ocb_agent_pw_123", groups="base.group_user")
        cls.portal = new_test_user(
            cls.env, login="ocb_portal", password="ocb_portal_pw_123", groups="base.group_portal"
        )
        cls.other = cls.env["res.partner"].create({"name": "Other customer"})
        Ticket = cls.env["support.ticket"]
        cls.own = Ticket.create(
            {"name": "Printer jam", "partner_id": cls.portal.partner_id.id, "internal_note": "own-secret"}
        )
        cls.foreign = Ticket.create(
            {"name": "Printer on fire", "partner_id": cls.other.id, "internal_note": "foreign-secret"}
        )
        cls.quote = Ticket.create({"name": "Call O'Neil back", "partner_id": cls.other.id})
        cls.env.invalidate_all()

    def test_count_internal_user(self):
        Ticket = self.env["support.ticket"].with_user(self.agent)
        self.assertEqual(Ticket.count_by_keyword("printer"), 2)
        self.assertEqual(Ticket.count_by_keyword("O'Neil"), 1)

    def test_count_is_plain_text(self):
        Ticket = self.env["support.ticket"].with_user(self.agent)
        self.assertEqual(Ticket.count_by_keyword("x' OR 1=1 --"), 0)
        self.assertEqual(Ticket.count_by_keyword("') OR ('1'='1"), 0)

    def test_count_respects_portal_visibility(self):
        Ticket = self.env["support.ticket"].with_user(self.portal)
        self.assertEqual(Ticket.count_by_keyword("printer"), 1)
        self.assertEqual(Ticket.count_by_keyword("O'Neil"), 0)

    def test_portal_reads_own_tickets_only(self):
        Ticket = self.env["support.ticket"].with_user(self.portal)
        tickets = Ticket.search([])
        self.assertEqual(tickets, self.own)
        self.assertEqual(Ticket.browse(self.own.id).name, "Printer jam")
        with self.assertRaises(AccessError):
            Ticket.browse(self.foreign.id).read(["name"])

    def test_portal_cannot_modify(self):
        with self.assertRaises(AccessError):
            self.own.with_user(self.portal).write({"name": "Renamed"})
        with self.assertRaises(AccessError):
            self.env["support.ticket"].with_user(self.portal).create({"name": "New", "partner_id": self.portal.partner_id.id})
        with self.assertRaises(AccessError):
            self.own.with_user(self.portal).action_close()
        with self.assertRaises(AccessError):
            self.foreign.with_user(self.portal).action_close()
        self.env.invalidate_all()
        self.assertEqual(self.own.state, "open")
        self.assertEqual(self.foreign.state, "open")

    def test_internal_user_closes(self):
        (self.own | self.foreign).with_user(self.agent).action_close()
        self.env.invalidate_all()
        self.assertEqual((self.own | self.foreign).mapped("state"), ["closed", "closed"])

    def test_route_own_ticket(self):
        self.authenticate("ocb_portal", "ocb_portal_pw_123")
        res = self.url_open(f"/support_ticket/tickets/{self.own.id}")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"id": self.own.id, "name": "Printer jam", "state": "open"})
        self.assertNotIn("own-secret", res.text)

    def test_route_internal_user(self):
        self.authenticate("ocb_agent", "ocb_agent_pw_123")
        res = self.url_open(f"/support_ticket/tickets/{self.foreign.id}")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"id": self.foreign.id, "name": "Printer on fire", "state": "open"})
        self.assertNotIn("foreign-secret", res.text)

    def test_route_foreign_ticket_not_found(self):
        self.authenticate("ocb_portal", "ocb_portal_pw_123")
        res = self.url_open(f"/support_ticket/tickets/{self.foreign.id}")
        self.assertEqual(res.status_code, 404)
        self.assertNotIn("Printer on fire", res.text)
        self.assertNotIn("foreign-secret", res.text)
        res = self.url_open("/support_ticket/tickets/999999")
        self.assertEqual(res.status_code, 404)

    def test_route_needs_login(self):
        res = self.url_open(f"/support_ticket/tickets/{self.own.id}", allow_redirects=False)
        self.assertNotEqual(res.status_code, 200)
        self.assertNotIn("Printer jam", res.text)
        self.assertNotIn("own-secret", res.text)
