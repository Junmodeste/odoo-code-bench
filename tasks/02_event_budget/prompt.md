Create an addon named `event_budget` (depends on `base` only) to prepare the budget of an event.

1. Model `event.budget` (description "Event Budget"):
   - `name` (Char, required)
   - `line_ids` (One2many to `event.budget.line`, inverse `budget_id`)
   - `total` (Float, computed and stored): the sum of the `amount` of its lines
   - `line_count` (Integer, computed, not stored): the number of lines
2. Model `event.budget.line` (description "Event Budget Line"):
   - `budget_id` (Many2one to `event.budget`, required; deleting a budget deletes its lines)
   - `name` (Char, required)
   - `quantity` (Float, default 1)
   - `unit_price` (Float)
   - `amount` (Float, computed and stored): `quantity * unit_price`
3. Totals must stay correct when a line is added, changed or removed.
4. A form view for `event.budget` showing the name, the lines in an editable list (name, quantity, unit price, amount)
   and the total; a list view; a window action and a top-level menu "Event Budgets".
5. Access rights: internal users (`base.group_user`) have full access to both models.
