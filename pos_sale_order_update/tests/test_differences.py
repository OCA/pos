# Copyright 2026 BINHEX Systems Solutions S.L. (https://www.binhex.es)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.tests import tagged

from .common import PosSaleOrderUpdateCommon


@tagged("post_install", "-at_install")
class TestSettlementDifferences(PosSaleOrderUpdateCommon):
    """The cashier chooses what to do with the differences: update the sale
    order, prices and discounts included, or sell everything in the Point of
    Sale and cancel the sale order."""

    @classmethod
    def setUpClass(cls, chart_template_ref=None):
        super().setUpClass(chart_template_ref=chart_template_ref)
        cls.main_pos_config.write(
            {"sale_settle_ask_differences": True, "sale_settle_allow_partial": True}
        )
        groups = (
            cls.env.ref("point_of_sale.group_pos_user")
            | cls.env.ref("sales_team.group_sale_salesman_all_leads")
            | cls.env.ref("stock.group_stock_user")
        )
        values = {
            "groups_id": [Command.set(groups.ids)],
            "company_id": cls.env.company.id,
            "company_ids": [Command.set(cls.env.company.ids)],
        }
        cls.cashier = cls.env["res.users"].create(
            {
                **values,
                "name": "Cashier",
                "login": "differences_cashier",
                "email": "differences_cashier@example.com",
            }
        )
        cls.supervisor = cls.env["res.users"].create(
            {
                **values,
                "name": "Supervisor",
                "login": "differences_supervisor",
                "email": "differences_supervisor@example.com",
            }
        )
        cls.supervisor.groups_id = [
            Command.link(
                cls.env.ref(
                    "pos_sale_order_update.pos_order_group_sale_settle_cancel"
                ).id
            )
        ]

    # --- One line per product (scenarios 1 to 3) --------------------------

    def test_price_and_quantity_updated(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 9.5, 9.0, proposed=sale_line)],
            sale_order=sale_order,
        )
        self.assertEqual(pos_order.sale_settle_state, "done")
        self.assertAlmostEqual(sale_line.product_uom_qty, 9.5)
        self.assertAlmostEqual(sale_line.price_unit, 9.0)
        self.assertIn("price", pos_order.sale_settle_message)
        self._assert_settled(sale_order)

    def test_discount_updated(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 10, 10.0, proposed=sale_line, discount=10)],
            sale_order=sale_order,
        )
        self.assertEqual(pos_order.sale_settle_state, "done")
        self.assertAlmostEqual(sale_line.discount, 10)
        self.assertAlmostEqual(sale_line.price_unit, 10.0)
        self._assert_settled(sale_order)

    # --- Several lines of the same product (scenario 4, cases a to c) -----

    def test_agreed_price_lines_settle_others_stay_in_pos(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [
                self._line(self.product_kg, 5, 10.0, proposed=sale_line),
                self._line(self.product_kg, 4, 10.0, proposed=sale_line),
                self._line(self.product_kg, 3, 10.0, proposed=sale_line, discount=10),
            ],
            sale_order=sale_order,
        )
        self.assertEqual(pos_order.sale_settle_state, "done")
        self.assertAlmostEqual(sale_line.product_uom_qty, 9)
        self.assertAlmostEqual(sale_line.price_unit, 10.0)
        self.assertEqual(sale_order.order_line, sale_line)
        discounted = pos_order.lines.filtered(lambda line: line.discount)
        self.assertFalse(
            discounted.sale_order_line_id
            or discounted.sale_settle_line_id
            or discounted.sale_order_origin_id
        )
        self._assert_settled(sale_order)

    def test_largest_quantity_settles_without_agreed_price(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [
                self._line(self.product_kg, 3, 8.0, proposed=sale_line),
                self._line(self.product_kg, 7, 9.0, proposed=sale_line),
            ],
            sale_order=sale_order,
        )
        self.assertEqual(pos_order.sale_settle_state, "done")
        self.assertAlmostEqual(sale_line.product_uom_qty, 7)
        self.assertAlmostEqual(sale_line.price_unit, 9.0)
        self.assertEqual(
            pos_order.lines.filtered("sale_order_line_id").mapped("qty"), [7]
        )
        self._assert_settled(sale_order)

    # --- Partial pickups (case d) -----------------------------------------

    def test_partial_with_other_price_splits_the_line(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 4, 10.0, proposed=sale_line, discount=10)],
            sale_order=sale_order,
            mode="partial",
        )
        self.assertEqual(pos_order.sale_settle_state, "done")
        new_line = sale_order.order_line - sale_line
        self.assertAlmostEqual(sale_line.product_uom_qty, 6)
        self.assertAlmostEqual(sale_line.discount, 0)
        self.assertAlmostEqual(new_line.product_uom_qty, 4)
        self.assertAlmostEqual(new_line.discount, 10)
        self.assertAlmostEqual(new_line.qty_delivered, 4)
        self.assertEqual(pos_order.lines.sale_order_line_id, new_line)
        pending = sale_order.picking_ids.filtered(
            lambda picking: picking.state not in ("done", "cancel")
        )
        self.assertAlmostEqual(sum(pending.move_ids.mapped("product_uom_qty")), 6)
        # The customer comes back for the rest at the agreed price.
        second = self._create_pos_order(
            [self._line(self.product_kg, 6, 10.0, proposed=sale_line)],
            sale_order=sale_order,
        )
        self.assertEqual(second.sale_settle_state, "done")
        self._assert_settled(sale_order)

    def test_definitive_after_pickup_with_new_price(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        self._create_pos_order(
            [self._line(self.product_kg, 4, 10.0, proposed=sale_line)],
            sale_order=sale_order,
            mode="partial",
        )
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 5, 9.0, proposed=sale_line)],
            sale_order=sale_order,
        )
        self.assertEqual(pos_order.sale_settle_state, "done")
        new_line = sale_order.order_line - sale_line
        self.assertAlmostEqual(sale_line.product_uom_qty, 4)
        self.assertAlmostEqual(sale_line.price_unit, 10.0)
        self.assertAlmostEqual(new_line.product_uom_qty, 5)
        self.assertAlmostEqual(new_line.price_unit, 9.0)
        self._assert_settled(sale_order)

    # --- Price above the agreed one (acceptance of the customer) ----------

    def test_price_increase_without_acceptance(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 10, 11.0, proposed=sale_line)],
            sale_order=sale_order,
        )
        self.assertEqual(pos_order.sale_settle_state, "incident")
        self.assertIn("not accepted", pos_order.sale_settle_message)
        self.assertAlmostEqual(sale_line.price_unit, 10.0)

    def test_price_increase_accepted(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 10, 11.0, proposed=sale_line)],
            sale_order=sale_order,
            confirmations=[
                self._confirmation(sale_line, "price", 10, ticket=10, price=11.0)
            ],
        )
        self.assertEqual(pos_order.sale_settle_state, "done")
        self.assertAlmostEqual(sale_line.price_unit, 11.0)
        self._assert_settled(sale_order)

    def test_price_increase_accepted_at_another_price(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 10, 11.0, proposed=sale_line)],
            sale_order=sale_order,
            confirmations=[
                self._confirmation(sale_line, "price", 10, ticket=10, price=10.5)
            ],
        )
        self.assertEqual(pos_order.sale_settle_state, "incident")

    def test_price_acceptance_without_increase(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 10, 10.0, proposed=sale_line)],
            sale_order=sale_order,
            confirmations=[
                self._confirmation(sale_line, "price", 10, ticket=10, price=10.0)
            ],
        )
        self.assertEqual(pos_order.sale_settle_state, "incident")

    def test_without_the_option_prices_are_not_updated(self):
        self.main_pos_config.sale_settle_ask_differences = False
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 10, 11.0, proposed=sale_line)],
            sale_order=sale_order,
            confirmations=[
                self._confirmation(sale_line, "price", 10, ticket=10, price=11.0)
            ],
        )
        self.assertEqual(pos_order.sale_settle_state, "incident")
        self.assertAlmostEqual(sale_line.price_unit, 10.0)

    def test_amounts_still_checked(self):
        """Updating prices never accepts amounts inconsistent with them."""
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        line = self._line(self.product_kg, 10, 9.0, proposed=sale_line)
        line["price_subtotal"] = line["price_subtotal_incl"] = 50.0
        pos_order = self._create_pos_order([line], sale_order=sale_order)
        self.assertEqual(pos_order.sale_settle_state, "incident")
        self.assertIn("expected", pos_order.sale_settle_message)
        self.assertAlmostEqual(sale_line.price_unit, 10.0)

    def test_cancelled_remainder_keeps_the_agreed_price(self):
        """Writing the quantity does not recompute the price from the
        pricelist."""
        sale_order = self._create_sale_order(
            [(self.product_kg, 10, 10.0), (self.product_unit, 2, 4.0)]
        )
        kg_line, unit_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 10, 10.0, proposed=kg_line)],
            sale_order=sale_order,
            confirmations=[self._confirmation(unit_line, "cancel", 2)],
        )
        self.assertEqual(pos_order.sale_settle_state, "done")
        self.assertAlmostEqual(unit_line.product_uom_qty, 0)
        self.assertAlmostEqual(unit_line.price_unit, 4.0)

    # --- Sell in the Point of Sale and cancel the sale order --------------

    def test_cancel_sale_order(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        picking = sale_order.picking_ids
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 9, 9.0, proposed=sale_line)],
            sale_order=sale_order,
            decision="cancel",
            user=self.supervisor,
        )
        self.assertEqual(pos_order.sale_settle_state, "done")
        self.assertEqual(pos_order.sale_settle_decision, "cancel")
        self.assertEqual(sale_order.state, "cancel")
        self.assertEqual(picking.state, "cancel")
        self.assertFalse(
            pos_order.lines.sale_order_line_id
            or pos_order.lines.sale_settle_line_id
            or pos_order.lines.sale_order_origin_id
        )

    def test_cancel_sale_order_with_down_payment(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        down_payment_line = self._pay_down_payment(sale_order, 20.0)
        pos_order = self._create_pos_order(
            [
                self._line(self.product_kg, 9, 10.0, proposed=sale_line),
                self._line(
                    self.down_payment_product, -1, 20.0, native=down_payment_line
                ),
            ],
            sale_order=sale_order,
            decision="cancel",
            user=self.supervisor,
        )
        self.assertEqual(pos_order.sale_settle_state, "done")
        self.assertEqual(sale_order.state, "cancel")
        self.assertIn("Down payment applied", pos_order.sale_settle_message)
        deduction = pos_order.lines.filtered(lambda line: line.qty < 0)
        self.assertAlmostEqual(deduction.price_subtotal_incl, -20.0)
        self.assertFalse(deduction.sale_order_line_id or deduction.sale_order_origin_id)
        # pos_sale did not add a down payment line to the cancelled order.
        self.assertEqual(
            sale_order.order_line.filtered("is_downpayment"), down_payment_line
        )

    def test_cancel_without_the_down_payment_deduction(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        self._pay_down_payment(sale_order, 20.0)
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 9, 10.0, proposed=sale_line)],
            sale_order=sale_order,
            decision="cancel",
            user=self.supervisor,
        )
        self.assertEqual(pos_order.sale_settle_state, "incident")
        self.assertEqual(sale_order.state, "sale")

    def test_cancel_needs_the_group(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 9, 9.0, proposed=sale_line)],
            sale_order=sale_order,
            decision="cancel",
            user=self.cashier,
        )
        self.assertEqual(pos_order.sale_settle_state, "incident")
        self.assertIn("not allowed to cancel", pos_order.sale_settle_message)
        self.assertEqual(sale_order.state, "sale")

    def test_cancel_after_partial_pickup(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        self._create_pos_order(
            [self._line(self.product_kg, 4, 10.0, proposed=sale_line)],
            sale_order=sale_order,
            mode="partial",
        )
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 6, 9.0, proposed=sale_line)],
            sale_order=sale_order,
            decision="cancel",
            user=self.supervisor,
        )
        self.assertEqual(pos_order.sale_settle_state, "incident")
        self.assertIn("partially picked up", pos_order.sale_settle_message)
        self.assertEqual(sale_order.state, "sale")

    def test_session_tells_who_can_cancel(self):
        self.main_pos_config.open_ui()
        for user, allowed in ((self.supervisor, True), (self.cashier, False)):
            session = self.main_pos_config.current_session_id.with_user(user)
            params = session._loader_params_res_users()
            self.assertEqual(
                session._get_pos_ui_res_users(params)["sale_settle_can_cancel"],
                allowed,
            )

    def test_cancel_not_possible(self):
        """Locked, invoiced or delivered sale orders are never cancelled."""
        locked = self._create_sale_order([(self.product_kg, 10, 10.0)])
        locked.action_done()
        invoiced = self._create_sale_order([(self.product_kg, 10, 10.0)])
        invoiced._create_invoices().action_post()
        delivered = self._create_sale_order([(self.product_kg, 10, 10.0)])
        delivered.picking_ids.move_ids.quantity_done = 10
        delivered.picking_ids.button_validate()
        for sale_order, message in (
            (locked, "locked"),
            (invoiced, "invoices"),
            (delivered, "validated transfers"),
        ):
            state = sale_order.state
            pos_order = self._create_pos_order(
                [self._line(self.product_kg, 9, 9.0, proposed=sale_order.order_line)],
                sale_order=sale_order,
                decision="cancel",
                user=self.supervisor,
            )
            self.assertEqual(pos_order.sale_settle_state, "incident")
            self.assertIn(message, pos_order.sale_settle_message)
            self.assertEqual(sale_order.state, state)
