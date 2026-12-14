from odoo import fields, models


class LibraryBook(models.Model):
    _name = "library.book"
    _description = "Book"

    name = fields.Char("Title", required=True)
    isbn = fields.Char("ISBN")
    author_ids = fields.Many2many("res.partner", string="Authors")
    pages = fields.Integer("Pages")
    state = fields.Selection(
        [("draft", "Draft"), ("available", "Available"), ("borrowed", "Borrowed")],
        required=True,
        default="draft",
    )

    _isbn_unique = models.Constraint("UNIQUE(isbn)", "Two books cannot share the same ISBN.")
    _pages_positive = models.Constraint("CHECK(pages >= 0)", "The number of pages cannot be negative.")
