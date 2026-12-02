from odoo import fields, models


class StockPickingType(models.Model):
    _inherit = "stock.picking.type"

    ask_carrier_on_validate = fields.Boolean(
        string="Ask Carrier on Validation",
        help="When an outgoing transfer of this type is validated without carrier "
        "nor tracking reference, ask the operator which carrier ships it.",
    )
