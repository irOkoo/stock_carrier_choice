from unittest import SkipTest
from unittest.mock import patch

from odoo.tests import HttpCase, new_test_user, tagged

from odoo.addons.stock_delivery.models.delivery_carrier import DeliveryCarrier
from .common import fake_fixed_send_shipping


@tagged("post_install", "-at_install")
class TestCarrierChoiceBarcodeTour(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if "stock_barcode" not in cls.env["ir.module.module"]._installed():
            raise SkipTest("stock_barcode is not installed")
        cls.user = new_test_user(
            cls.env, login="iro_tour_stock",
            groups="stock.group_stock_user,base.group_user",
        )
        warehouse = cls.env["stock.warehouse"].search(
            [("company_id", "=", cls.env.company.id)], limit=1
        )
        warehouse.out_type_id.write({"ask_carrier_on_validate": True, "print_label": True})
        stock_location = warehouse.lot_stock_id
        customer_location = cls.env.ref("stock.stock_location_customers")
        product = cls.env["product.product"].create(
            {"name": "Tour Lamp", "is_storable": True, "weight": 1.0,
             "barcode": "TOURLAMP01"}
        )
        cls.env["stock.quant"]._update_available_quantity(product, stock_location, 10.0)
        shipping = cls.env["product.product"].create({"name": "Shipping", "type": "service"})
        cls.carrier_fr = cls.env["delivery.carrier"].create({
            "name": "Carrier FR", "delivery_type": "fixed",
            "integration_level": "rate_and_ship",
            "product_id": shipping.id, "country_ids": [(6, 0, cls.env.ref("base.fr").ids)],
        })
        cls.env["delivery.carrier"].create({
            "name": "Carrier BE only", "delivery_type": "fixed",
            "integration_level": "rate_and_ship",
            "product_id": shipping.id, "country_ids": [(6, 0, cls.env.ref("base.be").ids)],
        })
        partner = cls.env["res.partner"].create(
            {"name": "Tour Client FR", "country_id": cls.env.ref("base.fr").id}
        )
        cls.picking = cls.env["stock.picking"].create({
            "partner_id": partner.id,
            "picking_type_id": warehouse.out_type_id.id,
            "location_id": stock_location.id,
            "location_dest_id": customer_location.id,
            "move_ids": [(0, 0, {
                "product_id": product.id, "product_uom_qty": 1.0,
                "location_id": stock_location.id, "location_dest_id": customer_location.id,
            })],
        })
        cls.picking.action_confirm()
        cls.picking.action_assign()
        cls.picking.move_ids.write({"quantity": 1.0, "picked": True})

    def test_barcode_validation_asks_carrier(self):
        url = f"/odoo/{self.picking.id}/action-stock_barcode.stock_barcode_picking_client_action"
        with patch.object(DeliveryCarrier, "fixed_send_shipping", fake_fixed_send_shipping):
            self.start_tour(url, "stock_carrier_choice_barcode_tour", login="iro_tour_stock")
        self.assertEqual(self.picking.state, "done")
        self.assertEqual(self.picking.carrier_id, self.carrier_fr)
        self.assertEqual(self.picking.carrier_tracking_ref, f"TRK-{self.picking.id}")
