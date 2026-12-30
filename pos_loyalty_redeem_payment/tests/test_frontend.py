from odoo import Command
from odoo.tests import tagged

from odoo.addons.point_of_sale.tests.test_frontend import TestPointOfSaleHttpCommon


@tagged("post_install", "-at_install")
class TestUi(TestPointOfSaleHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.voucher_payment_method = cls.env["pos.payment.method"].create(
            {
                "name": "Voucher",
                "receivable_account_id": cls.company_data[
                    "default_account_receivable"
                ].id,
                "journal_id": cls.company_data["default_journal_cash"].id,
                "company_id": cls.env.company.id,
                "used_for_loyalty_program": True,
            }
        )
        cls.main_pos_config.write(
            {"payment_method_ids": [Command.link(cls.voucher_payment_method.id)]}
        )
        cls.program1 = cls.configure_program()
        cls.card1 = cls.program1.coupon_ids

    @classmethod
    def configure_program(cls):
        LoyaltyProgram = cls.env["loyalty.program"]
        LoyaltyProgram.search([]).write({"pos_ok": False})
        cls.env.ref("loyalty.gift_card_product_50").write({"active": True})
        program_id = LoyaltyProgram.create_from_template("gift_card")["res_id"]
        gift_card_program = LoyaltyProgram.browse(program_id)
        gift_card_program.write(
            {
                "name": "Gift Card Program",
                "pos_report_print_id": cls.env.ref("loyalty.report_gift_card").id,
                "redeem_method": "payment_method",
                "pos_payment_method_ids": [Command.link(cls.voucher_payment_method.id)],
            }
        )
        cls.create_card(gift_card_program, "044123456", 50.0)
        return gift_card_program

    @classmethod
    def create_card(cls, program, code, points):
        return cls.env["loyalty.card"].create(
            {"program_id": program.id, "code": code, "points": points}
        )

    def get_voucher_payments(self):
        return self.env["pos.payment"].search(
            [("payment_method_id", "=", self.voucher_payment_method.id)]
        )

    def test_gift_card_as_redeem_payment(self):
        """
        1º Tour: Check that we have generate a new pos order
          paid with a gift card as payment method.
        2º Tour: Display error on redeeming an amount greater
          that allowed by total amount and code points.
        """
        self.start_pos_tour("GiftCardProgramAsRedeemPayment")
        # check order has been created and coupon points substracted
        voucher_payment = self.get_voucher_payments()
        self.assertEqual(len(voucher_payment), 1)
        self.assertEqual(voucher_payment.amount, 1.00)
        self.assertEqual(voucher_payment.coupon_id, self.card1)
        self.assertEqual(self.card1.points, 49.00)
        history = self.card1.history_ids
        self.assertEqual(len(history), 1)
        self.assertEqual(history.used, 1.00)
        self.assertEqual(history.order_model, "pos.payment")
        self.assertEqual(history.order_id, voucher_payment.id)
        self.assertEqual(
            history._get_order_description(),
            voucher_payment.pos_order_id.display_name,
        )
        # A payment is never redeemed twice
        voucher_payment.pos_order_id._apply_redeem_amount()
        self.assertEqual(self.card1.points, 49.00)
        self.assertEqual(len(self.card1.history_ids), 1)

        self.start_pos_tour("GiftCardProgramAsRedeemPayment2")
        self.assertEqual(self.card1.points, 49.00)

    def test_multiple_gift_cards_as_redeem_payment(self):
        """
        Check multiples gift card vouchers used as redeem payment
        in the same payment method.
        """
        card2 = self.create_card(self.program1, "044123457", 30.0)
        self.start_pos_tour("MultipleGiftCardsAsRedeemPayment")
        self.assertEqual(len(self.get_voucher_payments()), 2)
        self.assertEqual(self.card1.points, 49.00)
        self.assertAlmostEqual(card2.points, 25.72)

    def test_use_coupon_code_from_product_screen(self):
        """A gift card redeemed as payment cannot be used as a discount."""
        res = self.main_pos_config.use_coupon_code(
            "044123456", "2026-01-01 00:00:00", False, False
        )
        self.assertFalse(res["successful"])
        res = self.main_pos_config.with_context(
            payment_method_id=self.voucher_payment_method.id
        ).use_coupon_code("044123456", "2026-01-01 00:00:00", False, False)
        self.assertTrue(res["successful"])
        self.assertEqual(res["payload"]["coupon_id"], self.card1.id)

    def test_use_coupon_code_other_payment_method(self):
        """A gift card cannot be redeemed with a payment method of another
        program."""
        res = self.main_pos_config.with_context(
            payment_method_id=self.bank_payment_method.id
        ).use_coupon_code("044123456", "2026-01-01 00:00:00", False, False)
        self.assertFalse(res["successful"])

    def test_get_loy_card_reports_from_order(self):
        self.assertFalse(
            self.env["pos.order"].get_loy_card_reports_from_order(
                self.env["pos.order"].search([]).ids
            )
        )
        self.start_pos_tour("GiftCardProgramAsRedeemPayment")
        order = self.get_voucher_payments().pos_order_id
        report = self.env.ref("loyalty.report_gift_card")
        self.assertEqual(
            self.env["pos.order"].get_loy_card_reports_from_order(order.ids),
            {"coupon_report": {report.id: [self.card1.id]}},
        )

    def test_sell_gift_card_in_order_paid_with_gift_card(self):
        """The redeem history line must not prevent pos_loyalty from creating
        a gift card of the same program sold in the same order."""
        self.start_pos_tour("GiftCardProgramAsRedeemPayment")
        order = self.get_voucher_payments().pos_order_id
        order.confirm_coupon_programs(
            {
                "-1": {
                    "program_id": self.program1.id,
                    "points": 10.0,
                    "code": "NEWCARD",
                }
            }
        )
        new_card = self.program1.coupon_ids.filtered(lambda c: c.code == "NEWCARD")
        self.assertEqual(new_card.points, 10.0)
        self.assertEqual(new_card.source_pos_order_id, order)
        self.assertEqual(self.card1.points, 49.00)

    def test_switch_redeem_method_to_discount(self):
        self.program1.redeem_method = "discount"
        self.assertFalse(self.program1.pos_payment_method_ids)
        self.assertFalse(self.voucher_payment_method.program_id)
