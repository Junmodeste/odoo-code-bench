Create an addon named `company_expense` (depends on `web`) for a group of companies that share one
Odoo database: each company records its own expenses and must never see the expenses of the others.

1. Model `company.expense` (description "Company Expense"):
   - `name` (Char, "Description", required)
   - `date` (Date, required, default today)
   - `company_id` (Many2one to `res.company`, "Company", required, default the current company)
   - `currency_id` (Many2one to `res.currency`): the currency of the expense's company, read-only
   - `amount` (Monetary, "Amount", in `currency_id`): must be strictly positive, otherwise a
     `ValidationError` is raised
   - `partner_id` (Many2one to `res.partner`, "Supplier", required): the supplier must belong to the
     expense's company or to no company. Use Odoo's standard company consistency check, so linking a
     supplier of another company raises the `UserError` Odoo raises for inconsistent companies.
2. Multi-company isolation: a global record rule restricts `company.expense` to the companies the user
   has currently selected (the `allowed_company_ids` of the context, i.e. `company_ids` in a rule).
3. Model method `get_totals()` (decorated with `@api.model`): returns a dict mapping each company id
   to the sum of the `amount` of the expenses the current user can see in that company, computed with
   a single grouped query (no loop over the expenses). Companies without visible expenses are absent.
4. A PDF report (QWeb, `ir.actions.report` with `report_type` `qweb-pdf`) bound to `company.expense`
   with the report name `company_expense.report_company_expense`, printed in the company's
   `web.external_layout`. For each expense it shows the description, the supplier's name and the
   amount in the expense's currency.
5. A list view, a form view, a window action and a top-level menu "Company Expenses".
6. Access rights: internal users (`base.group_user`) have full access.
