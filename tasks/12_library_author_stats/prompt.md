The addon `library_stats` below gives correct results but is slow: it runs SQL queries for every author.
Return the whole fixed addon (same name, same models, same fields, same method). The behaviour must stay
exactly as described here:

1. Model `library.book`: `name` (required), `author_id` (required, deleted with the author), `pages`,
   `state` (`available` or `borrowed`, default `available`) and `active` (archived books do not count anywhere).
2. Model `library.author`: `name` (required), `book_ids` (One2many to `library.book`, inverse `author_id`) and three
   computed fields that **must stay computed and not stored** (no new database column):
   - `book_count`: number of (non-archived) books of the author;
   - `available_count`: number of those books in state `available`;
   - `total_pages`: sum of their `pages`.
   An author without books has 0 everywhere. The values must stay up to date in the same transaction when a book
   is created, modified, archived or deleted.
3. `get_report()` on a recordset of authors returns a list of dicts
   `{"name": ..., "books": ..., "available": ..., "pages": ...}` (same numbers as the fields above), one per
   author, sorted by author name.
4. Performance: reading these fields on a recordset of authors, or calling `get_report()` on it, must run a number
   of SQL queries that does **not grow with the number of authors** (30 authors must not cost more queries than 3).
5. Access rights: internal users (`base.group_user`) have full access to both models.

Current code:

`__manifest__.py`
```python
{
    "name": "Library Stats",
    "version": "19.0.1.0.0",
    "depends": ["base"],
    "data": [
        "security/ir.model.access.csv",
    ],
    "license": "LGPL-3",
    "installable": True,
}
```

`__init__.py`
```python
from . import models
```

`models/__init__.py`
```python
from . import library
```

`models/library.py`
```python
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
        Book = self.env["library.book"]
        for author in self:
            books = Book.search([("author_id", "=", author.id)])
            author.book_count = len(books)
            author.available_count = Book.search_count([("author_id", "=", author.id), ("state", "=", "available")])
            author.total_pages = sum(books.mapped("pages"))

    def get_report(self):
        report = []
        for author in self.sorted("name"):
            books = self.env["library.book"].search([("author_id", "=", author.id)])
            report.append({
                "name": author.name,
                "books": len(books),
                "available": len(books.filtered(lambda b: b.state == "available")),
                "pages": sum(books.mapped("pages")),
            })
        return report
```

`security/ir.model.access.csv`
```
id,name,model_id:id,group_id:id,perm_read,perm_write,perm_create,perm_unlink
access_library_book_user,library.book user,model_library_book,base.group_user,1,1,1,1
access_library_author_user,library.author user,model_library_author,base.group_user,1,1,1,1
```
