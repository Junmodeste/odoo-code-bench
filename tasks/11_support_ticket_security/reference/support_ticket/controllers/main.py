from odoo import http
from odoo.http import request


class SupportTicketController(http.Controller):
    @http.route("/support_ticket/tickets/<int:ticket_id>", type="http", auth="user", methods=["GET"])
    def ticket(self, ticket_id):
        # search() with the user's rights: a ticket the user cannot read is simply not found.
        ticket = request.env["support.ticket"].search_fetch([("id", "=", ticket_id)], ["name", "state"])
        if not ticket:
            return request.not_found()
        return request.make_json_response({"id": ticket.id, "name": ticket.name, "state": ticket.state})
