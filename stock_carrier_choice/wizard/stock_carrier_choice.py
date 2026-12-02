from odoo import api, fields, models
from odoo.exceptions import UserError


class StockCarrierChoice(models.TransientModel):
    _name = "stock.carrier.choice"
    _description = "Carrier Choice on Validation"

    carrier_id = fields.Many2one(
        "delivery.carrier",
        string="Carrier for All",
        help="Applied to every transfer that has no carrier selected on its own line.",
    )
    line_ids = fields.One2many("stock.carrier.choice.line", "wizard_id", string="Transfers")
    has_several_lines = fields.Boolean(compute="_compute_has_several_lines")

    @api.depends("line_ids")
    def _compute_has_several_lines(self):
        for wizard in self:
            wizard.has_several_lines = len(wizard.line_ids) > 1

    @api.onchange("carrier_id")
    def _onchange_carrier_id(self):
        if self.carrier_id:
            for line in self.line_ids:
                if self.carrier_id in line.allowed_carrier_ids:
                    line.carrier_id = self.carrier_id

    def action_confirm(self):
        self.ensure_one()
        for line in self.line_ids:
            carrier = line.carrier_id or self.carrier_id
            if not carrier:
                raise UserError(self.env._(
                    "Choose a carrier for %(picking)s.", picking=line.picking_id.display_name,
                ))
            if carrier not in line.picking_id.allowed_carrier_ids:
                raise UserError(self.env._(
                    "%(carrier)s cannot ship %(picking)s.",
                    carrier=carrier.display_name, picking=line.picking_id.display_name,
                ))
            line.picking_id.carrier_id = carrier
        pickings_to_validate = self.env["stock.picking"].browse(
            self.env.context.get("button_validate_picking_ids")
        ) or self.line_ids.picking_id
        return pickings_to_validate.button_validate()


class StockCarrierChoiceLine(models.TransientModel):
    _name = "stock.carrier.choice.line"
    _description = "Carrier Choice Line"

    wizard_id = fields.Many2one("stock.carrier.choice", required=True, ondelete="cascade")
    picking_id = fields.Many2one("stock.picking", string="Transfer", required=True, readonly=True)
    partner_id = fields.Many2one(related="picking_id.partner_id")
    allowed_carrier_ids = fields.Many2many(related="picking_id.allowed_carrier_ids")
    carrier_id = fields.Many2one(
        "delivery.carrier", string="Carrier", domain="[('id', 'in', allowed_carrier_ids)]",
    )
