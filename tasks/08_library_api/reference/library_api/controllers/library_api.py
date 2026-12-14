from odoo import http
from odoo.exceptions import UserError
from odoo.http import request


class LibraryApi(http.Controller):
    @http.route("/library_api/books", type="http", auth="public", methods=["GET"])
    def list_books(self):
        # sudo: public visitors have no access to api.book; only the three listed fields leave the server.
        books = request.env["api.book"].sudo().search_fetch([("available", "=", True)], ["name", "isbn"], order="name, id")
        return request.make_json_response([{"id": book.id, "name": book.name, "isbn": book.isbn} for book in books])

    @http.route("/library_api/books/<int:book_id>/borrow", type="jsonrpc", auth="user")
    def borrow_book(self, book_id):
        book = request.env["api.book"].browse(book_id).exists()
        if not book:
            raise UserError(request.env._("This book does not exist."))
        book._action_borrow()
        return {"id": book.id, "available": book.available}
