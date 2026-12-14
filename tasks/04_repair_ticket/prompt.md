Create an addon named `repair_ticket` (depends on `mail`) for a phone repair shop.

1. Model `repair.ticket` (description "Repair Ticket") with a chatter (`mail.thread`):
   - `name` (Char, "Reference", read-only): on creation it gets the next number of an `ir.sequence`
     with the code `repair.ticket`, prefix `RT/` and 4 digits (`RT/0001`, `RT/0002`, ...).
   - `partner_id` (Many2one to `res.partner`, "Customer", required)
   - `description` (Text)
   - `state` (Selection `new` / `in_progress` / `done` / `cancelled`, required, default `new`),
     tracked in the chatter: every change of state posts a tracking value.
2. Transition methods:
   - `action_start()`: `new` → `in_progress`
   - `action_done()`: `in_progress` → `done`
   - `action_cancel()`: `new` or `in_progress` → `cancelled`
   Any other transition raises a `UserError` and leaves the state unchanged.
3. A form view with a header holding the buttons of the three actions and the state as a status bar,
   and the chatter below the sheet; a list view; a window action and a top-level menu "Repairs".
4. Access rights: internal users (`base.group_user`) have full access.
