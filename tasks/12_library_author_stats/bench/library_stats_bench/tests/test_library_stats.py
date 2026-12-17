from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestLibraryStats(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user = new_test_user(cls.env, login="ocb_librarian", groups="base.group_user")
        Author = cls.env["library.author"]
        Book = cls.env["library.book"]
        # 29 authors with 2 counted books (one borrowed) and 1 archived book, plus one author without books.
        cls.authors = Author.create([{"name": f"Author {i:02d}"} for i in range(29)]) | Author.create(
            {"name": "Zz no books"}
        )
        Book.create(
            [
                vals
                for author in cls.authors[:29]
                for vals in (
                    {"name": "Kept", "author_id": author.id, "pages": 100},
                    {"name": "Lent", "author_id": author.id, "pages": 200, "state": "borrowed"},
                    {"name": "Old", "author_id": author.id, "pages": 400, "active": False},
                )
            ]
        )
        cls.env.flush_all()

    def _authors(self, records):
        return self.env["library.author"].with_user(self.user).browse(records.ids)

    def _count_queries(self, func):
        self.env.flush_all()
        self.env.invalidate_all()
        start = self.env.cr.sql_log_count
        func()
        self.env.flush_all()
        return self.env.cr.sql_log_count - start

    @staticmethod
    def _read_stats(authors):
        return [(a.book_count, a.available_count, a.total_pages) for a in authors]

    def test_fields_not_stored(self):
        fields = self.env["library.author"]._fields
        for name in ("book_count", "available_count", "total_pages"):
            self.assertTrue(fields[name].compute, name)
            self.assertFalse(fields[name].store, name)

    def test_values(self):
        authors = self._authors(self.authors)
        self.assertEqual(self._read_stats(authors[:1]), [(2, 1, 300)])
        self.assertEqual(self._read_stats(authors[-1:]), [(0, 0, 0)])
        self.assertEqual(self._read_stats(authors), [(2, 1, 300)] * 29 + [(0, 0, 0)])

    def test_values_follow_changes(self):
        author = self._authors(self.authors[:1])
        Book = self.env["library.book"].with_user(self.user)
        self.assertEqual(self._read_stats(author), [(2, 1, 300)])
        book = Book.create({"name": "New", "author_id": author.id, "pages": 50})
        self.assertEqual(self._read_stats(author), [(3, 2, 350)])
        book.state = "borrowed"
        self.assertEqual(self._read_stats(author), [(3, 1, 350)])
        book.pages = 70
        self.assertEqual(self._read_stats(author), [(3, 1, 370)])
        book.active = False
        self.assertEqual(self._read_stats(author), [(2, 1, 300)])
        Book.search([("author_id", "=", author.id), ("state", "=", "available")]).unlink()
        self.assertEqual(self._read_stats(author), [(1, 0, 200)])

    def test_report(self):
        authors = self._authors(self.authors)
        report = authors[::-1].get_report()
        self.assertEqual(len(report), 30)
        self.assertEqual(report[0], {"name": "Author 00", "books": 2, "available": 1, "pages": 300})
        self.assertEqual(report[-1], {"name": "Zz no books", "books": 0, "available": 0, "pages": 0})
        self.assertEqual([line["name"] for line in report], sorted(line["name"] for line in report))

    def _assert_constant(self, func):
        small, big = self.authors[:3], self.authors
        func(self._authors(self.authors[3:6]))  # warm the caches that do not depend on the authors (groups, rules)
        q_small = self._count_queries(lambda: func(self._authors(small)))
        q_big = self._count_queries(lambda: func(self._authors(big)))
        self.assertLessEqual(q_big, q_small + 1, f"{q_small} queries for 3 authors, {q_big} for 30")

    def test_fields_query_count(self):
        self._assert_constant(self._read_stats)

    def test_report_query_count(self):
        self._assert_constant(lambda authors: authors.get_report())
