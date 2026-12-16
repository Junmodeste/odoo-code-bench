The addon `support_ticket` below works for its users but has security flaws. Audit it and return the whole
fixed addon (same name, same model, same fields, same route). Legitimate users must keep the behaviour
described here:

1. Internal users (`base.group_user`) can read, create and write every ticket.
2. Portal users (`base.group_portal`) can only read the tickets whose `partner_id` is their own partner
   (`user.partner_id`). They cannot create, write or delete tickets, and they cannot see other tickets in any way.
3. `count_by_keyword(keyword)` returns the number of tickets **the current user can read** whose name contains
   `keyword` (case-insensitive). Any text is a valid keyword and must be treated as plain text.
4. `action_close()` closes the tickets, for users allowed to modify them only.
5. `GET /support_ticket/tickets/<int:ticket_id>` is for logged-in users only. It returns a JSON object
   `{"id": ..., "name": ..., "state": ...}` for a ticket the user can read, and a 404 response otherwise.
   It must never expose `internal_note` or any other field.

Current code:

`__manifest__.py`
```python
{
    "name": "Support Ticket",
    "version": "19.0.1.0.0",
    "depends": ["web"],
    "data": [
        "security/ir.model.access.csv",
    ],
    "license": "LGPL-3",
    "installable": True,
}
```

`__init__.py`
```python
from . import controllers
from . import models
```

`models/__init__.py`
```python
from . import support_ticket
```

`models/support_ticket.py`
```python
from odoo import fields, models


class SupportTicket(models.Model):
    _name = "support.ticket"
    _description = "Support Ticket"

    name = fields.Char(required=True)
    partner_id = fields.Many2one("res.partner", string="Customer")
    internal_note = fields.Text()
    state = fields.Selection([("open", "Open"), ("closed", "Closed")], default="open", required=True)

    def count_by_keyword(self, keyword):
        self.env.cr.execute("SELECT count(*) FROM support_ticket WHERE name ILIKE '%%%s%%'" % keyword)
        return self.env.cr.fetchone()[0]

    def action_close(self):
        self.sudo().write({"state": "closed"})
        return True
```

`controllers/__init__.py`
```python
from . import main
```

`controllers/main.py`
```python
from odoo import http
from odoo.http import request


class SupportTicketController(http.Controller):
    @http.route("/support_ticket/tickets/<int:ticket_id>", type="http", auth="public", methods=["GET"])
    def ticket(self, ticket_id):
        ticket = request.env["support.ticket"].sudo().browse(ticket_id)
        return request.make_json_response(ticket.read(["name", "state", "internal_note"])[0])
```

`security/ir.model.access.csv`
```
id,name,model_id:id,group_id:id,perm_read,perm_write,perm_create,perm_unlink
access_support_ticket_user,support.ticket user,model_support_ticket,base.group_user,1,1,1,1
access_support_ticket_portal,support.ticket portal,model_support_ticket,base.group_portal,1,1,0,0
```
