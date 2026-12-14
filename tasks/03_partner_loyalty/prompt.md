Create an addon named `partner_loyalty` (depends on `base` only) that adds a loyalty program to contacts.

1. On `res.partner`, add:
   - `loyalty_points` (Integer, "Loyalty Points", default 0)
   - `loyalty_level` (Selection `bronze` / `silver` / `gold`, computed and stored):
     `bronze` below 100 points, `silver` from 100 to 499, `gold` from 500.
2. `loyalty_points` can never be negative: saving a negative value must raise a `ValidationError`.
3. A public method `action_add_points(points)` on `res.partner` adds `points` to every partner of the recordset.
   It raises a `UserError` when `points` is not a positive integer.
4. Show both fields on the contact form, by inheriting the view `base.view_partner_form`
   (the level read-only).
