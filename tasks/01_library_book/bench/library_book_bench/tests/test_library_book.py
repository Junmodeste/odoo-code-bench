from psycopg2 import IntegrityError

from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, new_test_user, tagged
from odoo.tools import mute_logger

FAILURES = (ValidationError, IntegrityError)


@tagged("post_install", "-at_install")
class TestLibraryBook(TransactionCase):
    def test_fields(self):
        fields = self.env["library.book"]._fields
        self.assertTrue(fields["name"].required)
        self.assertEqual(fields["author_ids"].comodel_name, "res.partner")
        self.assertEqual(fields["author_ids"].type, "many2many")
        self.assertEqual(fields["pages"].type, "integer")
        self.assertEqual(fields["isbn"].type, "char")
        self.assertEqual(self.env["library.book"].create({"name": "Dune"}).state, "draft")
        selection = dict(fields["state"]._description_selection(self.env))
        self.assertEqual(set(selection), {"draft", "available", "borrowed"})

    def test_unique_isbn(self):
        self.env["library.book"].create({"name": "A", "isbn": "978-1"})
        self.env["library.book"].create([{"name": "No ISBN 1"}, {"name": "No ISBN 2"}])
        with mute_logger("odoo.sql_db"), self.assertRaises(Exception) as ctx, self.cr.savepoint():
            self.env["library.book"].create({"name": "B", "isbn": "978-1"})
            self.env.flush_all()
        self.assertIsInstance(ctx.exception, FAILURES)

    def test_negative_pages(self):
        with mute_logger("odoo.sql_db"), self.assertRaises(Exception) as ctx, self.cr.savepoint():
            self.env["library.book"].create({"name": "C", "pages": -1})
            self.env.flush_all()
        self.assertIsInstance(ctx.exception, FAILURES)

    def test_views_action_menu(self):
        action = self.env.ref("library_book.action_library_book")
        self.assertEqual(action.res_model, "library.book")
        self.assertIn("form", action.view_mode)
        views = self.env["library.book"].get_views([(False, "list"), (False, "form")])
        self.assertIn("isbn", views["views"]["list"]["arch"])
        for name in ("name", "isbn", "author_ids", "pages", "state"):
            self.assertIn(f'name="{name}"', views["views"]["form"]["arch"])
        menus = self.env["ir.ui.menu"].search([("action", "=", f"ir.actions.act_window,{action.id}")])
        self.assertTrue(menus.filtered(lambda m: "Library" in (m.parent_id.name or m.name)))

    def test_internal_user_access(self):
        user = new_test_user(self.env, login="ocb_internal", groups="base.group_user")
        self.env.invalidate_all()
        book = self.env["library.book"].with_user(user).create({"name": "Mine"})
        book.write({"pages": 10})
        self.assertEqual(book.pages, 10)
        book.unlink()
