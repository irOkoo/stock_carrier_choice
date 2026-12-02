from unittest.mock import patch

from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged

from odoo.addons.stock_delivery.models.delivery_carrier import DeliveryCarrier
from .common import fake_fixed_send_shipping


@tagged("post_install", "-at_install")
class TestCarrierChoice(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.warehouse = cls.env["stock.warehouse"].search(
            [("company_id", "=", cls.env.company.id)], limit=1
        )
        cls.out_type = cls.warehouse.out_type_id
        cls.out_type.write({"ask_carrier_on_validate": True, "print_label": True})
        cls.stock_location = cls.warehouse.lot_stock_id
        cls.customer_location = cls.env.ref("stock.stock_location_customers")
        cls.supplier_location = cls.env.ref("stock.stock_location_suppliers")

        cls.partner_fr = cls.env["res.partner"].create(
            {"name": "Client FR", "country_id": cls.env.ref("base.fr").id}
        )
        cls.product = cls.env["product.product"].create(
            {"name": "Lamp", "is_storable": True, "weight": 1.0}
        )
        cls.env["stock.quant"]._update_available_quantity(
            cls.product, cls.stock_location, 100.0
        )
        carrier_product = cls.env["product.product"].create(
            {"name": "Shipping", "type": "service"}
        )
        cls.carrier_fr = cls.env["delivery.carrier"].create({
            "name": "Carrier FR",
            "delivery_type": "fixed",
            "integration_level": "rate_and_ship",
            "product_id": carrier_product.id,
            "country_ids": [(6, 0, cls.env.ref("base.fr").ids)],
        })
        cls.carrier_be = cls.env["delivery.carrier"].create({
            "name": "Carrier BE only",
            "delivery_type": "fixed",
            "integration_level": "rate_and_ship",
            "product_id": carrier_product.id,
            "country_ids": [(6, 0, cls.env.ref("base.be").ids)],
        })

    def _create_picking(self, picking_type=None, **vals):
        picking_type = picking_type or self.out_type
        is_in = picking_type.code == "incoming"
        src = self.supplier_location if is_in else self.stock_location
        dest = self.stock_location if is_in else self.customer_location
        picking = self.env["stock.picking"].create({
            "partner_id": self.partner_fr.id,
            "picking_type_id": picking_type.id,
            "location_id": src.id,
            "location_dest_id": dest.id,
            "move_ids": [(0, 0, {
                "product_id": self.product.id,
                "product_uom_qty": 1.0,
                "location_id": src.id,
                "location_dest_id": dest.id,
            })],
            **vals,
        })
        picking.action_confirm()
        picking.action_assign()
        picking.move_ids.write({"quantity": 1.0, "picked": True})
        return picking

    def _assert_asks_carrier(self, res):
        self.assertIsInstance(
            res, dict, "Validation should return the carrier choice wizard"
        )
        self.assertEqual(res.get("res_model"), "stock.carrier.choice")
        wizard_model = self.env[res["res_model"]].with_context(**res.get("context", {}))
        return wizard_model.browse(res["res_id"])

    def _validate(self, pickings):
        with patch.object(DeliveryCarrier, "fixed_send_shipping", fake_fixed_send_shipping):
            return pickings.button_validate()

    def test_01_validate_without_carrier_asks_for_it(self):
        picking = self._create_picking()
        res = self._validate(picking)
        self._assert_asks_carrier(res)
        self.assertEqual(picking.state, "assigned", "The transfer must not be validated yet")

    def test_02_choice_resumes_validation_and_ships(self):
        picking = self._create_picking()
        wizard = self._assert_asks_carrier(self._validate(picking))
        self.assertEqual(wizard.line_ids.picking_id, picking)
        wizard.line_ids.carrier_id = self.carrier_fr
        with patch.object(DeliveryCarrier, "fixed_send_shipping", fake_fixed_send_shipping):
            wizard.action_confirm()
        self.assertEqual(picking.state, "done")
        self.assertEqual(picking.carrier_id, self.carrier_fr)
        self.assertEqual(picking.carrier_tracking_ref, f"TRK-{picking.id}",
                         "The carrier must be called once the choice is made")

    def test_03_transfer_with_carrier_is_not_asked(self):
        picking = self._create_picking(carrier_id=self.carrier_fr.id)
        res = self._validate(picking)
        self.assertIs(res, True)
        self.assertEqual(picking.state, "done")

    def test_04_transfer_with_tracking_ref_is_not_asked(self):
        picking = self._create_picking(carrier_tracking_ref="MANUAL-1")
        res = self._validate(picking)
        self.assertIs(res, True)
        self.assertEqual(picking.state, "done")
        self.assertFalse(picking.carrier_id)

    def test_05_receipt_is_not_asked(self):
        in_type = self.warehouse.in_type_id
        in_type.ask_carrier_on_validate = True
        picking = self._create_picking(picking_type=in_type)
        res = self._validate(picking)
        self.assertIs(res, True)
        self.assertEqual(picking.state, "done")

    def test_06_operation_type_not_flagged_is_not_asked(self):
        self.out_type.ask_carrier_on_validate = False
        picking = self._create_picking()
        res = self._validate(picking)
        self.assertIs(res, True)
        self.assertEqual(picking.state, "done")

    def test_07_several_transfers_one_line_each(self):
        p1 = self._create_picking()
        p2 = self._create_picking()
        p3 = self._create_picking(carrier_id=self.carrier_fr.id)
        wizard = self._assert_asks_carrier(self._validate(p1 | p2 | p3))
        self.assertEqual(wizard.line_ids.picking_id, p1 | p2,
                         "Only transfers without carrier get a line")
        wizard.carrier_id = self.carrier_fr
        with patch.object(DeliveryCarrier, "fixed_send_shipping", fake_fixed_send_shipping):
            wizard.action_confirm()
        self.assertEqual((p1 | p2 | p3).mapped("state"), ["done"] * 3)
        self.assertEqual((p1 | p2).carrier_id, self.carrier_fr)

    def test_08_carrier_not_allowed_for_transfer_is_refused(self):
        picking = self._create_picking()
        wizard = self._assert_asks_carrier(self._validate(picking))
        wizard.line_ids.carrier_id = self.carrier_be
        with self.assertRaises(UserError):
            wizard.action_confirm()
        self.assertEqual(picking.state, "assigned")

    def test_09_missing_choice_is_refused(self):
        picking = self._create_picking()
        wizard = self._assert_asks_carrier(self._validate(picking))
        with self.assertRaises(UserError):
            wizard.action_confirm()
        self.assertEqual(picking.state, "assigned")
