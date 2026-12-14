Create an addon named `library_api` (depends on `web`) that exposes a small HTTP API.

1. Model `api.book` (description "API Book"): `name` (Char, required), `isbn` (Char), `available` (Boolean, default True)
   and `note` (Text, an internal comment that must never be exposed publicly).
   Access rights: internal users (`base.group_user`) can read and write; portal and public users have no access.
2. Public route `GET /library_api/books` (HTTP, no login needed): returns a JSON array (content type
   `application/json`) of the available books only, each as `{"id": ..., "name": ..., "isbn": ...}`,
   sorted by name. It must not expose any other field.
3. JSON-RPC route `/library_api/books/<int:book_id>/borrow` for logged-in users only: marks the book as not
   available and returns `{"id": <id>, "available": false}`. It raises a `UserError` when the book is already
   borrowed or does not exist. It runs with the rights of the logged-in user (no `sudo`).
