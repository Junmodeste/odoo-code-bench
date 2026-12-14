Create an addon named `delivery_note` (depends on `web`) to print simple delivery notes.

1. Model `delivery.note` (description "Delivery Note"):
   - `name` (Char, required)
   - `partner_id` (Many2one to `res.partner`, "Customer", required)
   - `date` (Date, default: today)
   - `line_ids` (One2many to `delivery.note.line`, inverse `note_id`)
   - `total_quantity` (Float, computed and stored): the sum of the line quantities
2. Model `delivery.note.line` (description "Delivery Note Line"): `note_id` (Many2one, required, deleted with
   its note), `product_name` (Char, required) and `quantity` (Float, default 1).
3. A QWeb PDF report:
   - report action with the XML id `delivery_note.action_report_delivery_note`, for `delivery.note`,
     available in the "Print" menu of delivery notes;
   - its template is named `delivery_note.report_delivery_note`, one page per note in the company's
     external layout (`web.external_layout`);
   - each page shows the note name, the customer name, the date, a table with one row per line
     (product name and quantity) and, below the table, the text `Total quantity:` followed by the total.
4. List and form views (the form lists the lines in an editable list), a window action and a top-level menu
   "Delivery Notes".
5. Access rights: internal users (`base.group_user`) have full access to both models.
