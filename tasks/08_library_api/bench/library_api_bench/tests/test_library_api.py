from odoo.tests import HttpCase, new_test_user, tagged
from odoo.tests.common import JsonRpcException


@tagged("post_install", "-at_install")
class TestLibraryApi(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Book = cls.env["api.book"]
        cls.zola = Book.create({"name": "Zola", "isbn": "111", "note": "secret-note"})
        cls.achebe = Book.create({"name": "Achebe", "isbn": "222"})
        cls.gone = Book.create({"name": "Gone", "isbn": "333", "available": False})
        cls.user = new_test_user(cls.env, login="ocb_api", password="ocb_api_pw_123", groups="base.group_user")
        cls.portal = new_test_user(cls.env, login="ocb_portal", groups="base.group_portal")

    def test_public_list(self):
        res = self.url_open("/library_api/books")
        res.raise_for_status()
        self.assertIn("application/json", res.headers.get("Content-Type", ""))
        data = res.json()
        names = [book["name"] for book in data if book["id"] in (self.zola.id, self.achebe.id, self.gone.id)]
        self.assertEqual(names, ["Achebe", "Zola"])
        for book in data:
            self.assertEqual(set(book), {"id", "name", "isbn"})
        self.assertNotIn("secret-note", res.text)

    def test_borrow(self):
        self.authenticate("ocb_api", "ocb_api_pw_123")
        result = self.make_jsonrpc_request(f"/library_api/books/{self.achebe.id}/borrow")
        self.assertEqual(result, {"id": self.achebe.id, "available": False})
        self.achebe.invalidate_recordset()
        self.assertFalse(self.achebe.available)
        with self.assertRaises(JsonRpcException) as ctx:
            self.make_jsonrpc_request(f"/library_api/books/{self.achebe.id}/borrow")
        self.assertIn("UserError", ctx.exception.args[0])
        with self.assertRaises(JsonRpcException) as ctx:
            self.make_jsonrpc_request("/library_api/books/999999/borrow")
        self.assertIn("UserError", ctx.exception.args[0])

    def test_borrow_needs_login(self):
        with self.assertRaises(JsonRpcException):
            self.make_jsonrpc_request(f"/library_api/books/{self.zola.id}/borrow")
        self.zola.invalidate_recordset()
        self.assertTrue(self.zola.available)

    def test_access_rights(self):
        Book = self.env["api.book"]
        self.env.invalidate_all()
        self.assertTrue(Book.with_user(self.user).has_access("write"))
        self.assertFalse(Book.with_user(self.portal).has_access("read"))
        public = self.env.ref("base.public_user")
        self.assertFalse(Book.with_user(public).has_access("read"))
