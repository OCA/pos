# Copyright 2026 Roberto Fichera
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html)

from odoo.tests import tagged

from odoo.addons.point_of_sale.tests.test_frontend import TestPointOfSaleHttpCommon


@tagged("post_install", "-at_install")
class TestPosCustomerRequiredFrontend(TestPointOfSaleHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["res.partner"].create({"name": "Second Customer"})
        # pos_restricted_customer_list hides the customers that are not available
        if "available_in_pos" in cls.env["res.partner"]._fields:
            cls.env["res.partner"].search([]).available_in_pos = True

    def _start_tour(self, require_customer, suffix=""):
        self.main_pos_config.require_customer = require_customer
        self.main_pos_config.with_user(self.pos_user).open_ui()
        self.start_pos_tour(f"pos_customer_required_{require_customer}{suffix}")

    def test_required_before_starting_the_order(self):
        self._start_tour("order")

    def test_products_added_while_the_customer_list_is_open(self):
        self._start_tour("order", "_pending")

    def test_line_added_to_an_order_that_is_not_the_current_one(self):
        self._start_tour("order", "_not_current")

    def test_required_before_paying(self):
        self._start_tour("payment")
        orders = self.main_pos_config.current_session_id.order_ids.filtered(
            lambda order: order.state == "paid"
        )
        # The sale and its refund
        self.assertEqual(len(orders), 2)
        self.assertEqual(
            orders.partner_id.mapped("name"),
            ["Acme Corporation"],
        )
