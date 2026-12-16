# Copyright 2026 KMEE
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingHttpCommon
from odoo.addons.point_of_sale.tests.common import archive_products


@tagged("post_install", "-at_install")
class TestPosInstallmentUi(AccountTestInvoicingHttpCommon):
    chart_template = "generic_coa"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        env = cls.env
        company = cls.company_data["company"]
        cls.pos_user = env["res.users"].create(
            {
                "name": "Installment cashier",
                "login": "installment_cashier",
                "password": "installment_cashier",
                "groups_id": [
                    Command.link(env.ref("base.group_user").id),
                    Command.link(env.ref("point_of_sale.group_pos_user").id),
                ],
            }
        )
        pos_receivable = env["account.account"].create(
            {
                "code": "X1012",
                "name": "Account Receivable - Installment test",
                "account_type": "asset_receivable",
                "reconcile": True,
            }
        )
        company.account_default_pos_receivable_account_id = pos_receivable
        cash_method = env["pos.payment.method"].create(
            {
                "name": "Cash",
                "journal_id": cls.company_data["default_journal_cash"].id,
                "receivable_account_id": pos_receivable.id,
                "company_id": company.id,
            }
        )
        card_method = env["pos.payment.method"].create(
            {
                "name": "Card",
                "journal_id": cls.company_data["default_journal_bank"].id,
                "outstanding_account_id": (
                    cls.inbound_payment_method_line.payment_account_id.id
                ),
                "receivable_account_id": pos_receivable.id,
                "company_id": company.id,
            }
        )
        archive_products(env)
        env["product.product"].create(
            {
                "name": "Installment Item",
                "list_price": 100.0,
                "available_in_pos": True,
                "taxes_id": [Command.clear()],
            }
        )
        cls.config = env["pos.config"].create(
            {
                "name": "Installment shop",
                "module_pos_restaurant": False,
                "payment_method_ids": [Command.set((cash_method | card_method).ids)],
                "journal_id": cls.company_data["default_journal_sale"].id,
                "invoice_journal_id": cls.company_data["default_journal_sale"].id,
            }
        )
        cls.plan = env["payment.installment.plan"].create(
            {
                "name": "Card in installments",
                "currency_id": company.currency_id.id,
                "pos_payment_method_ids": [Command.set(card_method.ids)],
                "line_ids": [
                    Command.create({"installments": 3}),
                    Command.create({"installments": 10, "interest_percent": 8}),
                    Command.create(
                        {
                            "installments": 12,
                            "interest_percent": 10,
                            "interest_charged_by": "merchant",
                        }
                    ),
                ],
            }
        )

    def _run_tour(self, tour_name):
        self.config.open_ui()
        session = self.config.current_session_id
        if session.state == "opening_control":
            session.set_opening_control(0, None)
        self.start_tour(
            f"/pos/ui?config_id={self.config.id}",
            tour_name,
            login="installment_cashier",
        )
        return self.env["pos.order"].search(
            [("config_id", "=", self.config.id)], order="id desc", limit=1
        )

    def test_issuer_interest_tour(self):
        """The cashier picks an option charged by the card issuer, after trying
        one charged by the store and removing it: the order stays at 100."""
        order = self._run_tour("PosPaymentInstallmentTour")
        payment = order.payment_ids
        self.assertEqual(order.amount_total, 100.0)
        self.assertEqual(len(order.lines), 1)
        self.assertEqual(payment.amount, 100.0)
        self.assertEqual(payment.installments, 10)
        self.assertEqual(payment.installment_interest_amount, 8.0)
        self.assertEqual(payment.installment_interest_charged_by, "provider")
        self.assertEqual(payment.payment_ref_no, "123456")
        self.assertEqual(payment.payment_method_authcode, "A1B2C3")
        self.assertEqual(payment.card_brand, "Visa")

    def test_store_surcharge_tour(self):
        order = self._run_tour("PosPaymentInstallmentSurchargeTour")
        payment = order.payment_ids
        surcharge_product = self.config.installment_surcharge_product_id
        self.assertEqual(order.amount_total, 110.0)
        self.assertEqual(
            order.lines.filtered(
                lambda line: line.product_id == surcharge_product
            ).price_subtotal_incl,
            10.0,
        )
        self.assertEqual(payment.amount, 110.0)
        self.assertEqual(payment.installments, 12)
        self.assertEqual(payment.installment_interest_amount, 10.0)
        self.assertEqual(payment.installment_interest_charged_by, "merchant")

    def test_edit_amount_tour(self):
        """The interest follows the amount typed on a split payment."""
        order = self._run_tour("PosPaymentInstallmentEditAmountTour")
        card = order.payment_ids.filtered(
            lambda payment: payment.payment_method_id.name == "Card"
        )
        cash = order.payment_ids - card
        self.assertEqual(order.amount_total, 100.0)
        self.assertEqual(card.amount, 55.0)
        self.assertEqual(card.installments, 10)
        self.assertEqual(card.installment_interest_amount, 4.4)
        self.assertEqual(card.installment_interest_charged_by, "provider")
        self.assertEqual(cash.amount, 45.0)
        self.assertFalse(card._get_installment_divergence())

    def test_option_lost_tour(self):
        """Below the minimum installment the option goes away with its surcharge,
        and a line with no option left is validated as a single payment."""
        self.plan.min_installment_amount = 5.0
        order = self._run_tour("PosPaymentInstallmentOptionLostTour")
        card = order.payment_ids.filtered(
            lambda payment: payment.payment_method_id.name == "Card"
        )
        cash = order.payment_ids - card
        self.assertEqual(order.amount_total, 100.0)
        self.assertEqual(len(order.lines), 1)
        self.assertEqual(card.installments, 1)
        self.assertEqual(card.amount, 1.0)
        self.assertEqual(cash.amount, 99.0)

    def test_typing_below_minimum_tour(self):
        """The cashier types 50 over a 12x line: the window waits for the
        validation, and the option chosen there is the one paid."""
        self.plan.min_installment_amount = 5.0
        order = self._run_tour("PosPaymentInstallmentTypingTour")
        card = order.payment_ids.filtered(
            lambda payment: payment.payment_method_id.name == "Card"
        )
        cash = order.payment_ids - card
        self.assertEqual(order.amount_total, 100.0)
        self.assertEqual(len(order.lines), 1)
        self.assertEqual(card.amount, 50.0)
        self.assertEqual(card.installments, 10)
        self.assertEqual(card.installment_interest_amount, 4.0)
        self.assertEqual(card.installment_interest_charged_by, "provider")
        self.assertEqual(card.payment_ref_no, "123456")
        self.assertEqual(cash.amount, 50.0)
