# Copyright 2026 BINHEX Systems Solutions S.L. (https://www.binhex.es)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.exceptions import AccessError, UserError
from odoo.tests import tagged

from .common import PosSaleOrderUpdateCommon


@tagged("post_install", "-at_install")
class TestSettlementSecurity(PosSaleOrderUpdateCommon):
    @classmethod
    def setUpClass(cls, chart_template_ref=None):
        super().setUpClass(chart_template_ref=chart_template_ref)
        # pos_sale itself needs sales and stock rights to settle orders.
        groups = (
            cls.env.ref("point_of_sale.group_pos_user")
            | cls.env.ref("sales_team.group_sale_salesman_all_leads")
            | cls.env.ref("stock.group_stock_user")
        )
        cls.cashier = cls.env["res.users"].create(
            {
                "name": "Settlement Cashier",
                "login": "settlement_cashier",
                # pos_sale logs the picking changes as the cashier.
                "email": "settlement_cashier@example.com",
                "groups_id": [Command.set(groups.ids)],
                "company_id": cls.env.company.id,
                "company_ids": [Command.set(cls.env.company.ids)],
            }
        )

    def _settled_order(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 9.5, 10.0, proposed=sale_line)],
            sale_order=sale_order,
        )
        return sale_order, pos_order

    def test_control_fields_server_only(self):
        _sale_order, pos_order = self._settled_order()
        with self.assertRaises(AccessError):
            pos_order.with_user(self.cashier).write({"sale_settle_state": "none"})
        with self.assertRaises(AccessError):
            pos_order.with_user(self.cashier).with_context(
                sale_settle_internal=True
            ).write({"sale_settle_state": "none"})
        with self.assertRaises(AccessError):
            pos_order.sale_settle_sale_order_id.with_user(self.cashier).write(
                {"pos_settle_count": 0}
            )

    def test_control_fields_not_on_create(self):
        with self.assertRaises(AccessError):
            self.env["pos.order"].with_user(self.cashier).create(
                {
                    **self._draft_order_values(),
                    "sale_settle_state": "done",
                }
            )

    def test_confirmation_of_another_sale_order(self):
        """The record rule accepts a draft settlement order; the line must
        also belong to its sale order."""
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        other = self._create_sale_order([(self.product_kg, 5, 10.0)])
        pos_order = self._draft_settlement_order(sale_order)
        with self.assertRaises(AccessError):
            self.env["pos.order.sale.settle.confirmation"].with_user(
                self.cashier
            ).create(
                {
                    "pos_order_id": pos_order.id,
                    "sale_line_id": other.order_line.id,
                    "kind": "cancel",
                    "ordered_qty": 5,
                    "charged_before_qty": 0,
                    "charged_ticket_qty": 0,
                }
            )

    def test_server_sets_control_fields(self):
        """The protections only apply to users: the server writes freely."""
        pos_order = (
            self.env["pos.order"]
            .sudo()
            .create({**self._draft_order_values(), "sale_settle_state": "none"})
        )
        self.assertEqual(pos_order.sale_settle_state, "none")
        sale_order = (
            self.env["sale.order"]
            .sudo()
            .create({"partner_id": self.partner.id, "pos_settle_count": 1})
        )
        self.assertEqual(sale_order.pos_settle_count, 1)

    def test_input_fields_immutable_after_payment(self):
        sale_order, pos_order = self._settled_order()
        with self.assertRaises(AccessError):
            pos_order.with_user(self.cashier).write({"sale_settle_mode": "partial"})

    def test_confirmations_immutable_after_payment(self):
        sale_order, pos_order = self._settled_order()
        Confirmation = self.env["pos.order.sale.settle.confirmation"].with_user(
            self.cashier
        )
        with self.assertRaises(AccessError):
            Confirmation.create(
                {
                    "pos_order_id": pos_order.id,
                    "sale_line_id": sale_order.order_line.id,
                    "kind": "cancel",
                    "ordered_qty": 10,
                    "charged_before_qty": 0,
                    "charged_ticket_qty": 0,
                }
            )

    def test_cashier_settlement(self):
        """A cashier with sales rights settles; control fields are written by
        the server only."""
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 9.5, 10.0, proposed=sale_line)],
            sale_order=sale_order,
            user=self.cashier,
        )
        self.assertEqual(pos_order.sale_settle_state, "done")
        self.assertAlmostEqual(sale_line.product_uom_qty, 9.5)

    def test_mark_resolved(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 10, 12.0, proposed=sale_line)],
            sale_order=sale_order,
        )
        self.assertEqual(pos_order.sale_settle_state, "incident")
        with self.assertRaises(AccessError):
            pos_order.with_user(self.cashier).action_sale_settle_mark_resolved()
        pos_order.action_sale_settle_mark_resolved()
        self.assertEqual(pos_order.sale_settle_state, "resolved")
        self.assertEqual(pos_order.sale_settle_resolved_uid, self.env.user)
        with self.assertRaises(UserError):
            pos_order.action_sale_settle_mark_resolved()

    def test_resolved_is_not_a_settlement(self):
        sale_order = self._create_sale_order([(self.product_kg, 10, 10.0)])
        sale_line = sale_order.order_line
        incident = self._create_pos_order(
            [self._line(self.product_kg, 10, 12.0, proposed=sale_line)],
            sale_order=sale_order,
        )
        incident.action_sale_settle_mark_resolved()
        pos_order = self._create_pos_order(
            [self._line(self.product_kg, 9.5, 10.0, proposed=sale_line)],
            sale_order=sale_order,
        )
        self.assertEqual(pos_order.sale_settle_state, "done")
