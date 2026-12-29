# Copyright 2026 Roberto Fichera
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html)

from odoo.tests import tagged

from odoo.addons.point_of_sale.tests.test_frontend import TestPointOfSaleHttpCommon


@tagged("post_install", "-at_install")
class TestPosInvoiceRequiredFrontend(TestPointOfSaleHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["res.partner"].create(
            [
                {"name": "Private Customer"},
                {"name": "Business Customer", "is_company": True},
            ]
        )
        # pos_restricted_customer_list hides the customers that are not available
        if "available_in_pos" in cls.env["res.partner"]._fields:
            cls.env["res.partner"].search([]).available_in_pos = True

    def _start_tour(self, require_invoice, tour):
        self.main_pos_config.require_invoice = require_invoice
        self.main_pos_config.with_user(self.pos_user).open_ui()
        self.start_pos_tour(f"pos_invoice_required_{tour}")
        return self.main_pos_config.current_session_id.order_ids.filtered(
            lambda order: order.state in ("paid", "done")
        )

    def test_required(self):
        order = self._start_tour("required", "required")
        self.assertEqual(len(order), 1)
        self.assertEqual(order.account_move.state, "posted")

    def test_required_with_an_order_already_open(self):
        order = self._start_tour("optional", "required_open_order")
        self.assertEqual(len(order), 1)
        self.assertEqual(order.account_move.state, "posted")

    def test_no(self):
        order = self._start_tour("no", "no")
        self.assertEqual(len(order), 1)
        self.assertFalse(order.account_move)

    def test_no_with_a_company_partner(self):
        order = self._start_tour("no", "company_partner")
        self.assertEqual(len(order), 1)
        self.assertEqual(order.partner_id.name, "Business Customer")
        self.assertFalse(order.account_move)

    def _enable_fast_payment(self):
        self.main_pos_config.write(
            {
                "use_fast_payment": True,
                "fast_payment_method_ids": self.bank_payment_method.ids,
            }
        )

    def _check_refund_has_credit_note(self, orders):
        """Return whether the credit note is linked to the refunded invoice"""
        self.assertEqual(len(orders), 2)
        refund = orders.filtered("is_refund")
        self.assertEqual(refund.account_move.move_type, "out_refund")
        self.assertEqual(refund.account_move.state, "posted")
        return refund.account_move.reversed_entry_id == (orders - refund).account_move

    def test_required_with_fast_payment(self):
        self._enable_fast_payment()
        order = self._start_tour("required", "required_fast")
        self.assertEqual(len(order), 1)
        self.assertEqual(order.account_move.state, "posted")

    def test_no_with_the_refund_of_an_invoiced_order(self):
        orders = self._start_tour("optional", "no_refund")
        self.assertTrue(self._check_refund_has_credit_note(orders))

    def test_no_with_a_refund_restored_offline(self):
        """The browser keeps the refund, not the order it refunds"""
        orders = self._start_tour("optional", "no_refund_offline")
        # The link to the invoice is not checked: core does not send the refunded
        # line of a refund when that line is not loaded, whatever the setting
        self._check_refund_has_credit_note(orders)

    def test_no_with_a_refund_restored_from_the_server(self):
        """Another browser gets the refund, not the order it refunds"""
        self._start_tour("optional", "no_refund_draft")
        self._enable_fast_payment()
        orders = self._start_tour("no", "no_refund_fast")
        self.assertTrue(self._check_refund_has_credit_note(orders))
