# Copyright 2026 BINHEX Systems Solutions S.L. (https://www.binhex.es)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from unittest.mock import patch

from odoo import Command
from odoo.tests import tagged

from .common import PosSaleOrderUpdateCommon


@tagged("post_install", "-at_install")
class TestSettlement(PosSaleOrderUpdateCommon):
    # --- Definitive settlement (RN-07, RN-08) ---------------------------

    def test_definitive_more_weight(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 10.59, 10.0, proposed=sale_line)],
            sale_order=sale_order,
        )
        self.assertEqual(pos_order.sale_settle_state, "done")
        self.assertEqual(pos_order.lines.sale_order_line_id, sale_line)
        self.assertAlmostEqual(sale_line.product_uom_qty, 10.59)
        self._assert_settled(sale_order)

    def test_definitive_with_products_outside_the_order(self):
        """Products not in the sale order are sold in the same order as
        standard Point of Sale lines and are not added to the sale order."""
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [
                self._line(self.product_kg, 6.2, 10.0, proposed=sale_line),
                self._line(self.product_unit, 3, 4.0),
                self._line(self.product_kg, 4.1, 10.0, proposed=sale_line),
            ],
            sale_order=sale_order,
        )
        self.assertEqual(pos_order.sale_settle_state, "done")
        self.assertAlmostEqual(sale_line.product_uom_qty, 10.3)
        self.assertEqual(sale_order.order_line, sale_line)
        extra = pos_order.lines.filtered(
            lambda line: line.product_id == self.product_unit
        )
        self.assertFalse(extra.sale_order_line_id or extra.sale_order_origin_id)
        self._assert_settled(sale_order)

    def test_partial_with_products_outside_the_order(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        self.main_pos_config.sale_settle_allow_partial = True
        pos_order = self._create_pos_order(
            [
                self._line(self.product_kg, 4, 10.0, proposed=sale_line),
                self._line(self.product_unit, 2, 5.0),
            ],
            sale_order=sale_order,
            mode="partial",
        )
        self.assertEqual(pos_order.sale_settle_state, "done")
        self.assertAlmostEqual(sale_line.product_uom_qty, 10)
        self.assertAlmostEqual(sale_line.qty_delivered, 4)
        self.assertEqual(sale_order.order_line, sale_line)

    def test_definitive_several_packages_less_weight(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        self._create_pos_order(
            [
                self._line(self.product_kg, 3.2, 10.0, proposed=sale_line),
                self._line(self.product_kg, 3.4, 10.0, proposed=sale_line),
                self._line(self.product_kg, 2.9, 10.0, proposed=sale_line),
            ],
            sale_order=sale_order,
        )
        self.assertAlmostEqual(sale_line.product_uom_qty, 9.5)
        self._assert_settled(sale_order)

    def test_definitive_with_loaded_line(self):
        """A loaded line (native link) also counts (RN-08)."""
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        self._create_pos_order(
            [self._line(self.product_kg, 9.8, 10.0, native=sale_line)],
            sale_order=sale_order,
        )
        self.assertAlmostEqual(sale_line.product_uom_qty, 9.8)
        self._assert_settled(sale_order)

    def test_uom_conversion(self):
        """Sale line in grams: price and quantity are converted (RN-05)."""
        sale_order = self._create_sale_order(
            [(self.product_kg, 10000, 0.01, self.uom_gram)]
        )
        sale_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 10.5, 10.0, proposed=sale_line)],
            sale_order=sale_order,
        )
        self.assertEqual(pos_order.sale_settle_state, "done")
        self.assertAlmostEqual(sale_line.product_uom_qty, 10500)

    def test_definitive_line_not_charged_requires_confirmation(self):
        sale_order = self._create_sale_order(
            [(self.product_kg, 10, 10.0), (self.product_unit, 2, 5.0)]
        )
        kg_line, unit_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 9.8, 10.0, proposed=kg_line)],
            sale_order=sale_order,
        )
        self.assertEqual(pos_order.sale_settle_state, "incident")
        self.assertEqual(pos_order.sale_settle_incident_type, "commercial")
        self.assertFalse(pos_order.lines.sale_order_line_id)
        self.assertAlmostEqual(kg_line.product_uom_qty, 10)
        self.assertAlmostEqual(unit_line.product_uom_qty, 2)

    def test_definitive_cancel_confirmed(self):
        sale_order = self._create_sale_order(
            [(self.product_kg, 10, 10.0), (self.product_unit, 2, 5.0)]
        )
        kg_line, unit_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 9.8, 10.0, proposed=kg_line)],
            sale_order=sale_order,
            confirmations=[self._confirmation(unit_line, "cancel", 2)],
        )
        self.assertEqual(pos_order.sale_settle_state, "done")
        self.assertAlmostEqual(unit_line.product_uom_qty, 0)
        self._assert_settled(sale_order)

    def test_outdated_confirmation(self):
        sale_order = self._create_sale_order(
            [(self.product_kg, 10, 10.0), (self.product_unit, 2, 5.0)]
        )
        kg_line, unit_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 9.8, 10.0, proposed=kg_line)],
            sale_order=sale_order,
            confirmations=[self._confirmation(unit_line, "cancel", 3)],
        )
        self.assertEqual(pos_order.sale_settle_state, "incident")
        self.assertAlmostEqual(unit_line.product_uom_qty, 2)

    def test_price_label_line_blocks_definitive(self):
        """A product of the sale order without link (e.g. price label)."""
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [
                self._line(self.product_kg, 5, 10.0, proposed=sale_line),
                self._line(self.product_kg, 1, 50.0),
            ],
            sale_order=sale_order,
        )
        self.assertEqual(pos_order.sale_settle_state, "incident")
        self.assertAlmostEqual(sale_line.product_uom_qty, 10)

    def test_second_definitive_settlement_rejected(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        self._create_pos_order(
            [self._line(self.product_kg, 9.5, 10.0, proposed=sale_line)],
            sale_order=sale_order,
        )
        second = self._create_pos_order(
            [self._line(self.product_kg, 1, 10.0, proposed=sale_line)],
            sale_order=sale_order,
        )
        self.assertEqual(second.sale_settle_state, "incident")
        self.assertAlmostEqual(sale_line.product_uom_qty, 9.5)

    # --- Partial pickup (RN-06, RN-08) ----------------------------------

    def test_partial_not_allowed(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 4, 10.0, proposed=sale_line)],
            sale_order=sale_order,
            mode="partial",
        )
        self.assertEqual(pos_order.sale_settle_state, "incident")

    def test_partial_never_reduces(self):
        self.main_pos_config.sale_settle_allow_partial = True
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 4, 10.0, proposed=sale_line)],
            sale_order=sale_order,
            mode="partial",
        )
        self.assertEqual(pos_order.sale_settle_state, "done")
        self.assertAlmostEqual(sale_line.product_uom_qty, 10)
        self.assertEqual(sale_order.invoice_status, "to invoice")
        # Second pickup, definitive: 4 + 6.2 kg.
        self._create_pos_order(
            [self._line(self.product_kg, 6.2, 10.0, proposed=sale_line)],
            sale_order=sale_order,
        )
        self.assertAlmostEqual(sale_line.product_uom_qty, 10.2)
        self._assert_settled(sale_order)

    def test_partial_excess_requires_confirmation(self):
        self.main_pos_config.sale_settle_allow_partial = True
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        rejected = self._create_pos_order(
            [self._line(self.product_kg, 11, 10.0, proposed=sale_line)],
            sale_order=sale_order,
            mode="partial",
        )
        self.assertEqual(rejected.sale_settle_state, "incident")
        accepted = self._create_pos_order(
            [self._line(self.product_kg, 11, 10.0, proposed=sale_line)],
            sale_order=sale_order,
            mode="partial",
            confirmations=[self._confirmation(sale_line, "excess", 10, 0, 11)],
        )
        self.assertEqual(accepted.sale_settle_state, "done")
        self.assertAlmostEqual(sale_line.product_uom_qty, 11)

    # --- Commercial checks (RN-09) ----------------------------------------

    def test_proposed_price_mismatch(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 10, 12.0, proposed=sale_line)],
            sale_order=sale_order,
        )
        self.assertEqual(pos_order.sale_settle_state, "incident")
        self.assertEqual(pos_order.sale_settle_incident_type, "commercial")
        self.assertAlmostEqual(sale_line.product_uom_qty, 10)

    def test_loaded_line_price_modified(self):
        """Commercial checks also apply to native links (R05-01)."""
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 10, 9.0, native=sale_line)],
            sale_order=sale_order,
        )
        self.assertEqual(pos_order.sale_settle_state, "incident")

    def test_locked_sale_order(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_order.action_done()
        sale_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 9.5, 10.0, proposed=sale_line)],
            sale_order=sale_order,
        )
        self.assertEqual(pos_order.sale_settle_state, "incident")
        self.assertIn("locked", pos_order.sale_settle_message)
        self.assertAlmostEqual(sale_line.product_uom_qty, 10)

    def test_validated_transfer(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        picking = sale_order.picking_ids
        picking.move_ids.quantity_done = 10
        picking.button_validate()
        self.assertEqual(picking.state, "done")
        sale_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 9.5, 10.0, proposed=sale_line)],
            sale_order=sale_order,
        )
        self.assertEqual(pos_order.sale_settle_state, "incident")
        self.assertIn("transfers", pos_order.sale_settle_message)
        self.assertAlmostEqual(sale_line.product_uom_qty, 10)

    def test_untrusted_settlement_data(self):
        """Malformed data sent by the Point of Sale is discarded (RN-16)."""
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        other = self._create_sale_order([(self.product_kg, 5, 10.0)])
        sale_line = sale_order.order_line
        PosOrder = self.env["pos.order"]
        for item in (
            "cancel",
            {"kind": "remove", "sale_line_id": sale_line.id},
            {"kind": "cancel", "sale_line_id": str(sale_line.id)},
            {"kind": "cancel", "sale_line_id": other.order_line.id},
            {"kind": "cancel", "sale_line_id": sale_line.id, "ordered_qty": "x"},
        ):
            self.assertEqual(
                PosOrder._sale_settle_prepare_confirmation(sale_order, item), {}
            )
        if not self.main_pos_config.current_session_id:
            self.main_pos_config.open_ui()
        session = self.main_pos_config.current_session_id
        missing_id = self.env["sale.order"].search([], order="id desc", limit=1).id + 1
        for settle in ("x", {"order_id": str(sale_order.id)}, {"order_id": missing_id}):
            self.assertEqual(
                PosOrder._sale_settle_order_fields(
                    {"sale_settle": settle, "pos_session_id": session.id}
                ),
                {},
            )
        fields = PosOrder._sale_settle_order_fields(
            {
                "sale_settle": {
                    "order_id": sale_order.id,
                    "mode": "other",
                    "confirmations": [{"kind": "cancel", "sale_line_id": "x"}],
                },
                "pos_session_id": session.id,
            }
        )
        self.assertFalse(fields["sale_settle_mode"])
        self.assertEqual(fields["sale_settle_confirmation_ids"], [Command.clear()])
        missing_line_id = (
            self.env["sale.order.line"].search([], order="id desc", limit=1).id + 1
        )
        for line_id in (str(sale_line.id), missing_line_id):
            values = self.env["pos.order.line"]._order_line_fields(
                [
                    0,
                    0,
                    {
                        "name": "Line",
                        "product_id": self.product_kg.id,
                        "tax_ids": [Command.clear()],
                        "sale_settle_line_id": line_id,
                    },
                ]
            )[2]
            self.assertFalse(values["sale_settle_line_id"])

    def test_invoiced_sale_order(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_order._create_invoices().action_post()
        sale_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 9.5, 10.0, proposed=sale_line)],
            sale_order=sale_order,
        )
        self.assertEqual(pos_order.sale_settle_state, "incident")
        self.assertAlmostEqual(sale_line.product_uom_qty, 10)

    def test_rounding_per_line_tolerance(self):
        """3 x 0.335 kg at 10.01: 10.05 charged against 10.06 (RN-17)."""
        sale_order = self._create_sale_order([(self.product_kg, 1, 10.01)])
        sale_line = sale_order.order_line
        lines = []
        for _index in range(3):
            line = self._line(self.product_kg, 0.335, 10.01, proposed=sale_line)
            line["price_subtotal"] = line["price_subtotal_incl"] = 3.35
            lines.append(line)
        pos_order = self._create_pos_order(lines, sale_order=sale_order)
        self.assertEqual(pos_order.sale_settle_state, "done")
        self.assertAlmostEqual(sale_line.product_uom_qty, 1.005)

    # --- Identity (RN-09 a, RN-10, DA-13) ---------------------------------

    def test_integrity_other_customer(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        messages = len(sale_order.message_ids)
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 10, 10.0, native=sale_line)],
            sale_order=sale_order,
            partner=self.other_partner,
        )
        self.assertEqual(pos_order.sale_settle_state, "incident")
        self.assertEqual(pos_order.sale_settle_incident_type, "integrity")
        # The incompatible native link is detached before pos_sale runs.
        self.assertFalse(pos_order.lines.sale_order_line_id)
        self.assertAlmostEqual(sale_line.product_uom_qty, 10)
        self.assertEqual(len(sale_order.message_ids), messages)

    def test_integrity_foreign_line(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        other_order = self._create_sale_order([(self.product_kg, 5, 10.0)])
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 5, 10.0, proposed=other_order.order_line)],
            sale_order=sale_order,
        )
        self.assertEqual(pos_order.sale_settle_incident_type, "integrity")
        self.assertAlmostEqual(other_order.order_line.product_uom_qty, 5)

    # --- Down payments (RN-12) ----------------------------------------------

    def test_down_payment_deducted(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        down_payment_line = self._pay_down_payment(sale_order, 20.0)
        pos_order = self._create_pos_order(
            [
                self._line(self.product_kg, 9.5, 10.0, proposed=sale_line),
                self._line(
                    self.down_payment_product, -1, 20.0, native=down_payment_line
                ),
            ],
            sale_order=sale_order,
        )
        self.assertEqual(pos_order.sale_settle_state, "done")
        self._assert_settled(sale_order)

    def test_down_payment_missing(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        self._pay_down_payment(sale_order, 20.0)
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 9.5, 10.0, proposed=sale_line)],
            sale_order=sale_order,
        )
        self.assertEqual(pos_order.sale_settle_state, "incident")

    def test_down_payment_in_partial(self):
        self.main_pos_config.sale_settle_allow_partial = True
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        down_payment_line = self._pay_down_payment(sale_order, 20.0)
        pos_order = self._create_pos_order(
            [
                self._line(self.product_kg, 4, 10.0, proposed=sale_line),
                self._line(
                    self.down_payment_product, -1, 20.0, native=down_payment_line
                ),
            ],
            sale_order=sale_order,
            mode="partial",
        )
        self.assertEqual(pos_order.sale_settle_state, "incident")

    # --- Feature disabled (RN-16) -------------------------------------------

    def test_feature_disabled(self):
        self.main_pos_config.sale_settle_update_order = False
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 9.5, 10.0, proposed=sale_line)],
            sale_order=sale_order,
        )
        self.assertFalse(pos_order.sale_settle_sale_order_id)
        self.assertEqual(pos_order.sale_settle_state, "none")
        self.assertFalse(pos_order.lines.sale_order_line_id)
        self.assertAlmostEqual(sale_line.product_uom_qty, 10)

    # --- Defensive checks (RN-09, RN-16, RN-20) ---------------------------

    def test_feature_disabled_before_processing(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        pos_order = self._draft_settlement_order(sale_order)
        self.main_pos_config.sale_settle_update_order = False
        pos_order._sale_settle_process()
        self.assertEqual(pos_order.sale_settle_state, "none")

    def test_identity_without_sale_order(self):
        pos_order = self._draft_settlement_order()
        self.assertIn("does not exist", pos_order._sale_settle_check_identity())

    def test_integrity_other_company(self):
        company = self.company_data_2["company"]
        sale_order = (
            self.env["sale.order"]
            .with_company(company)
            .create(
                {
                    "partner_id": self.partner.id,
                    "company_id": company.id,
                    "order_line": [
                        Command.create(
                            {
                                "product_id": self.product_kg.id,
                                "product_uom_qty": 10,
                                "price_unit": 10.0,
                                "tax_id": [Command.clear()],
                            }
                        )
                    ],
                }
            )
        )
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 9.5, 10.0, proposed=sale_order.order_line)],
            sale_order=sale_order,
        )
        self.assertEqual(pos_order.sale_settle_state, "incident")
        # The multi-company record rule already denies the access...
        self.assertEqual(pos_order.sale_settle_incident_type, "integrity")
        self.assertIn("not allowed", pos_order.sale_settle_message)
        self.assertFalse(pos_order.lines.sale_settle_line_id)
        self.assertAlmostEqual(sale_order.order_line.product_uom_qty, 10)
        # ... and, with both companies active, the company is checked.
        companies = self.env.company | company
        error = pos_order.with_context(
            allowed_company_ids=companies.ids
        )._sale_settle_check_identity()
        self.assertIn("another company", error)

    def test_integrity_foreign_confirmation(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        other = self._create_sale_order([(self.product_kg, 5, 10.0)])
        pos_order = self._draft_settlement_order(sale_order)
        # Only possible bypassing the import and the access checks.
        self.env["pos.order.sale.settle.confirmation"].sudo().create(
            {
                "pos_order_id": pos_order.id,
                "sale_line_id": other.order_line.id,
                "kind": "cancel",
                "ordered_qty": 5,
                "charged_before_qty": 0,
                "charged_ticket_qty": 0,
            }
        )
        pos_order._sale_settle_process()
        self.assertEqual(pos_order.sale_settle_incident_type, "integrity")
        self.assertIn("confirmation", pos_order.sale_settle_message)

    def test_identity_without_sale_rights(self):
        """A cashier without sales rights cannot settle (RN-09 a)."""
        user = self.env["res.users"].create(
            {
                "name": "PoS Only Cashier",
                "login": "pos_only_cashier",
                "email": "pos_only_cashier@example.com",
                "groups_id": [
                    Command.set(self.env.ref("point_of_sale.group_pos_user").ids)
                ],
            }
        )
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        pos_order = self._draft_settlement_order(sale_order)
        error = pos_order.with_user(user)._sale_settle_check_identity()
        self.assertIn("not allowed", error)

    def test_identity_changed_while_coordinating(self):
        """Identity is checked again once the sale order is coordinated
        (RN-20); the coordination is rolled back."""
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        SaleOrder = type(self.env["sale.order"])
        coordinate = SaleOrder._pos_settle_coordinate
        other_partner = self.other_partner

        def concurrent_change(record):
            coordinate(record)
            record.partner_id = other_partner

        with patch.object(SaleOrder, "_pos_settle_coordinate", concurrent_change):
            pos_order = self._create_pos_order(
                [self._line(self.product_kg, 9.5, 10.0, proposed=sale_line)],
                sale_order=sale_order,
            )
        self.assertEqual(pos_order.sale_settle_incident_type, "integrity")
        self.assertEqual(sale_order.partner_id, self.partner)
        self.assertFalse(pos_order.lines.sale_order_line_id)
        self.assertAlmostEqual(sale_line.product_uom_qty, 10)

    def test_other_currency(self):
        pricelist = self.env["product.pricelist"].create(
            {"name": "Other Currency", "currency_id": self.currency_data["currency"].id}
        )
        sale_order = self._create_sale_order(
            [(self.product_kg, 10, 10.0)], confirm=False
        )
        sale_order.pricelist_id = pricelist
        sale_order.action_confirm()
        sale_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 9.5, 10.0, proposed=sale_line)],
            sale_order=sale_order,
        )
        self.assertEqual(pos_order.sale_settle_incident_type, "commercial")
        self.assertIn("currency", pos_order.sale_settle_message)

    def test_cancelled_remainder_alone_in_its_transfer(self):
        """A cancelled remainder whose transfer has no other pending moves
        cancels it (RN-08)."""
        sale_order = self._create_sale_order([(self.product_unit, 2, 5.0)])
        sale_line = sale_order.order_line
        picking = sale_order.picking_ids
        sale_line.with_context(skip_procurement=True).product_uom_qty = 0
        pos_order = self._draft_settlement_order(sale_order)
        pos_order._sale_settle_adjust_unlinked_moves(sale_line)
        self.assertEqual(picking.state, "cancel")
