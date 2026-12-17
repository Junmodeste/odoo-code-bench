from odoo import api, fields, models


class LibraryBook(models.Model):
    _name = "library.book"
    _description = "Library Book"

    name = fields.Char(required=True)
    author_id = fields.Many2one("library.author", required=True, ondelete="cascade", index=True)
    pages = fields.Integer()
    state = fields.Selection(
        [("available", "Available"), ("borrowed", "Borrowed")], default="available", required=True
    )
    active = fields.Boolean(default=True)


class LibraryAuthor(models.Model):
    _name = "library.author"
    _description = "Library Author"
    _order = "name"

    name = fields.Char(required=True)
    book_ids = fields.One2many("library.book", "author_id", string="Books")
    book_count = fields.Integer(compute="_compute_stats")
    available_count = fields.Integer(compute="_compute_stats")
    total_pages = fields.Integer(compute="_compute_stats")

    @api.depends("book_ids.state", "book_ids.pages", "book_ids.active")
    def _compute_stats(self):
        # One grouped query for the whole recordset (archived books are excluded by active_test).
        stats = {}
        groups = self.env["library.book"]._read_group(
            [("author_id", "in", self.ids)], ["author_id", "state"], ["__count", "pages:sum"]
        )
        for author, state, count, pages in groups:
            total = stats.setdefault(author.id, [0, 0, 0])
            total[0] += count
            total[1] += count if state == "available" else 0
            total[2] += pages
        for author in self:
            author.book_count, author.available_count, author.total_pages = stats.get(author.id, (0, 0, 0))

    def get_report(self):
        return [
            {
                "name": author.name,
                "books": author.book_count,
                "available": author.available_count,
                "pages": author.total_pages,
            }
            for author in self.sorted("name")
        ]
