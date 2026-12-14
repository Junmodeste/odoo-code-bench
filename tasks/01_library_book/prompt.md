Create an addon named `library_book` (depends on `base` only) to manage the books of a small library.

1. Model `library.book` (description "Book") with these fields:
   - `name` (Char, "Title", required)
   - `isbn` (Char, "ISBN")
   - `author_ids` (Many2many to `res.partner`, "Authors")
   - `pages` (Integer, "Pages")
   - `state` (Selection `draft` "Draft" / `available` "Available" / `borrowed` "Borrowed", required, default `draft`)
2. Two books cannot share the same ISBN (books without ISBN are allowed). Saving a duplicate must fail.
3. The number of pages cannot be negative. Saving a negative value must fail.
4. A list view showing title, ISBN and state, a form view with every field, a window action
   with the XML id `library_book.action_library_book` (list and form) and a top-level menu "Library" opening it.
5. Access rights: internal users (`base.group_user`) can read, create, write and delete books.
