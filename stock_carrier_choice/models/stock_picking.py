from odoo import models


class StockPicking(models.Model):
    _inherit = "stock.picking"

    def _pre_action_done_hook(self):
        res = super()._pre_action_done_hook()
        if res is True:
            pickings_without_carrier = self._get_pickings_to_ask_carrier()
            if pickings_without_carrier:
                return pickings_without_carrier._action_generate_carrier_choice_wizard()
        return res

    def _get_pickings_to_ask_carrier(self):
        """Outgoing transfers of a flagged operation type, without carrier nor tracking ref."""
        return self.filtered(
            lambda p: p.picking_type_code == "outgoing"
            and p.picking_type_id.ask_carrier_on_validate
            and not p.carrier_id
            and not p.carrier_tracking_ref
        )

    def _action_generate_carrier_choice_wizard(self):
        view = self.env.ref("stock_carrier_choice.view_stock_carrier_choice_form")
        wizard = self.env["stock.carrier.choice"].create({
            "line_ids": [(0, 0, {"picking_id": picking.id}) for picking in self],
        })
        return {
            "name": self.env._("Choose the carrier"),
            "type": "ir.actions.act_window",
            "res_model": "stock.carrier.choice",
            "view_mode": "form",
            "views": [(view.id, "form")],
            "target": "new",
            "res_id": wizard.id,
            "context": self.env.context,
        }
