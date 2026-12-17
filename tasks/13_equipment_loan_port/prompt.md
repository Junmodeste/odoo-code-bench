The addon `equipment_loan` below was written for Odoo 16.0 and works there. Port it to **Odoo 19.0** (Community):
return the whole ported addon (same name, same models, same fields, same methods, same XML ids). It must install on
Odoo 19.0 and keep exactly the behaviour it has on Odoo 16.0:

1. `equipment.item`: `code` is unique; the display name is `[<code>] <name>` (for example `[EQ-001] Drill`) and
   searching an item by name (`name_search`, many2one input) matches its code or its name.
2. `equipment.loan`: a new loan gets the next number of the sequence `equipment.loan` (prefix `LOAN/`), also when
   several loans are created in one call; a name given at creation is kept.
3. `action_start()` (draft loans only) and `action_return()` (ongoing or late loans only) raise a `UserError`
   otherwise.
4. The scheduled action `ir_cron_mark_late` (daily) calls `_cron_mark_late()`, which marks ongoing loans whose
   due date is past as `late`.
5. `get_open_loan_counts()` returns `{partner_id: number of ongoing or late loans}` (partners without such a loan are
   not in the dict).
6. Views: list and form views for both models; the actions open the list view, then the form view. In the loan form,
   the Start and Return buttons are hidden depending on the state, and the item and borrower are read-only outside
   the draft state.
7. Access rights: internal users (`base.group_user`) have full access to both models.

Current code (Odoo 16.0):

`__manifest__.py`
```python
{
    "name": "Equipment Loan",
    "version": "16.0.1.0.0",
    "depends": ["base"],
    "data": [
        "security/ir.model.access.csv",
        "data/equipment_data.xml",
        "views/equipment_views.xml",
    ],
    "license": "LGPL-3",
    "installable": True,
}
```

`__init__.py`
```python
from . import models
```

`models/__init__.py`
```python
from . import equipment
```

`models/equipment.py`
```python
from odoo import _, api, fields, models
from odoo.exceptions import UserError


class EquipmentItem(models.Model):
    _name = "equipment.item"
    _description = "Equipment Item"
    _order = "code"

    name = fields.Char(required=True)
    code = fields.Char(required=True)
    loan_ids = fields.One2many("equipment.loan", "item_id", string="Loans")

    _sql_constraints = [
        ("code_unique", "unique(code)", "The equipment code must be unique."),
    ]

    def name_get(self):
        return [(item.id, "[%s] %s" % (item.code, item.name)) for item in self]

    @api.model
    def _name_search(self, name, args=None, operator="ilike", limit=100, name_get_uid=None):
        args = args or []
        domain = []
        if name:
            domain = ["|", ("code", operator, name), ("name", operator, name)]
        return self._search(domain + args, limit=limit, access_rights_uid=name_get_uid)


class EquipmentLoan(models.Model):
    _name = "equipment.loan"
    _description = "Equipment Loan"
    _order = "date_start desc, id desc"

    name = fields.Char(readonly=True, copy=False, default="/")
    item_id = fields.Many2one("equipment.item", required=True, ondelete="restrict")
    partner_id = fields.Many2one("res.partner", string="Borrower", required=True)
    date_start = fields.Date(default=fields.Date.context_today, required=True)
    date_due = fields.Date(required=True)
    state = fields.Selection(
        [("draft", "Draft"), ("ongoing", "Ongoing"), ("late", "Late"), ("returned", "Returned")],
        default="draft",
        required=True,
    )

    @api.model
    def create(self, vals):
        if vals.get("name", "/") == "/":
            vals["name"] = self.env["ir.sequence"].next_by_code("equipment.loan") or "/"
        return super().create(vals)

    def action_start(self):
        if any(loan.state != "draft" for loan in self):
            raise UserError(_("Only draft loans can be started."))
        self.write({"state": "ongoing"})

    def action_return(self):
        if any(loan.state not in ("ongoing", "late") for loan in self):
            raise UserError(_("Only ongoing or late loans can be returned."))
        self.write({"state": "returned"})

    @api.model
    def _cron_mark_late(self):
        late = self.search([("state", "=", "ongoing"), ("date_due", "<", fields.Date.context_today(self))])
        late.write({"state": "late"})

    @api.model
    def get_open_loan_counts(self):
        groups = self._read_group(
            [("state", "in", ("ongoing", "late"))], ["partner_id"], ["partner_id"], lazy=False
        )
        return {group["partner_id"][0]: group["__count"] for group in groups}
```

`security/ir.model.access.csv`
```
id,name,model_id:id,group_id:id,perm_read,perm_write,perm_create,perm_unlink
access_equipment_item_user,equipment.item user,model_equipment_item,base.group_user,1,1,1,1
access_equipment_loan_user,equipment.loan user,model_equipment_loan,base.group_user,1,1,1,1
```

`data/equipment_data.xml`
```xml
<?xml version="1.0" encoding="utf-8"?>
<odoo>
    <record id="seq_equipment_loan" model="ir.sequence">
        <field name="name">Equipment Loan</field>
        <field name="code">equipment.loan</field>
        <field name="prefix">LOAN/</field>
        <field name="padding">4</field>
        <field name="company_id" eval="False"/>
    </record>

    <record id="ir_cron_mark_late" model="ir.cron">
        <field name="name">Equipment loans: mark late loans</field>
        <field name="model_id" ref="model_equipment_loan"/>
        <field name="state">code</field>
        <field name="code">model._cron_mark_late()</field>
        <field name="interval_number">1</field>
        <field name="interval_type">days</field>
        <field name="numbercall">-1</field>
        <field name="doall" eval="False"/>
    </record>
</odoo>
```

`views/equipment_views.xml`
```xml
<?xml version="1.0" encoding="utf-8"?>
<odoo>
    <record id="equipment_item_view_tree" model="ir.ui.view">
        <field name="name">equipment.item.tree</field>
        <field name="model">equipment.item</field>
        <field name="arch" type="xml">
            <tree>
                <field name="code"/>
                <field name="name"/>
            </tree>
        </field>
    </record>

    <record id="equipment_item_view_form" model="ir.ui.view">
        <field name="name">equipment.item.form</field>
        <field name="model">equipment.item</field>
        <field name="arch" type="xml">
            <form>
                <sheet>
                    <group>
                        <field name="code"/>
                        <field name="name"/>
                    </group>
                    <field name="loan_ids" readonly="1">
                        <tree>
                            <field name="name"/>
                            <field name="partner_id"/>
                            <field name="date_due"/>
                            <field name="state"/>
                        </tree>
                    </field>
                </sheet>
            </form>
        </field>
    </record>

    <record id="equipment_loan_view_tree" model="ir.ui.view">
        <field name="name">equipment.loan.tree</field>
        <field name="model">equipment.loan</field>
        <field name="arch" type="xml">
            <tree decoration-danger="state == 'late'">
                <field name="name"/>
                <field name="item_id"/>
                <field name="partner_id"/>
                <field name="date_start"/>
                <field name="date_due"/>
                <field name="state"/>
            </tree>
        </field>
    </record>

    <record id="equipment_loan_view_form" model="ir.ui.view">
        <field name="name">equipment.loan.form</field>
        <field name="model">equipment.loan</field>
        <field name="arch" type="xml">
            <form>
                <header>
                    <button name="action_start" string="Start" type="object" class="oe_highlight" states="draft"/>
                    <button name="action_return" string="Return" type="object"
                            attrs="{'invisible': [('state', 'not in', ('ongoing', 'late'))]}"/>
                    <field name="state" widget="statusbar" statusbar_visible="draft,ongoing,returned"/>
                </header>
                <sheet>
                    <div class="oe_title">
                        <h1><field name="name"/></h1>
                    </div>
                    <group>
                        <field name="item_id" attrs="{'readonly': [('state', '!=', 'draft')]}"/>
                        <field name="partner_id" attrs="{'readonly': [('state', '!=', 'draft')]}"/>
                        <field name="date_start"/>
                        <field name="date_due"/>
                    </group>
                </sheet>
            </form>
        </field>
    </record>

    <record id="equipment_item_action" model="ir.actions.act_window">
        <field name="name">Equipment</field>
        <field name="res_model">equipment.item</field>
        <field name="view_mode">tree,form</field>
    </record>

    <record id="equipment_loan_action" model="ir.actions.act_window">
        <field name="name">Loans</field>
        <field name="res_model">equipment.loan</field>
        <field name="view_mode">tree,form</field>
    </record>

    <menuitem id="equipment_menu_root" name="Equipment Loans"/>
    <menuitem id="equipment_loan_menu" parent="equipment_menu_root" action="equipment_loan_action" sequence="10"/>
    <menuitem id="equipment_item_menu" parent="equipment_menu_root" action="equipment_item_action" sequence="20"/>
</odoo>
```
