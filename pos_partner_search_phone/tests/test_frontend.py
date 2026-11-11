# Copyright 2026 Solvos Consultoría Informática, S.L. (<https://www.solvos.es>)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import Command
from odoo.tests import tagged

from odoo.addons.point_of_sale.tests.test_frontend import TestPointOfSaleHttpCommon


@tagged("post_install", "-at_install")
class TestUi(TestPointOfSaleHttpCommon):
    def _create_order(self, partner, paid=False):
        product = self.desk_pad.product_variant_id
        order = self.env["pos.order"].create(
            {
                "session_id": self.main_pos_config.current_session_id.id,
                "partner_id": partner.id,
                "amount_tax": 0,
                "amount_total": product.lst_price,
                "amount_paid": 0,
                "amount_return": 0,
                "lines": [
                    Command.create(
                        {
                            "product_id": product.id,
                            "qty": 1,
                            "price_unit": product.lst_price,
                            "price_subtotal": product.lst_price,
                            "price_subtotal_incl": product.lst_price,
                        }
                    )
                ],
            }
        )
        if paid:
            self.env["pos.make.payment"].with_context(active_id=order.id).create(
                {"payment_method_id": self.bank_payment_method.id}
            ).check()
        return order

    def test_search_orders_by_phone(self):
        self.partner_test_1.phone = "600111222"
        self.partner_test_2.phone = "911333444"
        self.main_pos_config.with_user(self.pos_user).open_ui()
        self.main_pos_config.current_session_id.set_opening_control(0, "")
        for partner in self.partner_test_1 + self.partner_test_2:
            self._create_order(partner)
            self._create_order(partner, paid=True)
        self.start_pos_tour("SearchOrdersByPhone")
