# Copyright 2026 KMEE
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.exceptions import ValidationError
from odoo.tests import tagged

from odoo.addons.point_of_sale.tests.common import TestPoSCommon

from ..hooks import post_init_hook


@tagged("post_install", "-at_install")
class TestPosPaymentInstallment(TestPoSCommon):
    chart_template = "generic_coa"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.plan = cls.env["payment.installment.plan"].create(
            {
                "name": "Card in installments",
                "currency_id": cls.company_currency.id,
                "pos_payment_method_ids": [
                    Command.set((cls.bank_pm1 | cls.bank_split_pm1).ids)
                ],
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
        cls.surcharge_product = cls.env.ref(
            "account_payment_installment.product_installment_surcharge"
        )

    def setUp(self):
        super().setUp()
        self.config = self.basic_config
        self.product100 = self.create_product("Product_100", self.categ_basic, 100, 50)
        self.open_new_session()

    def _issuer_values(self):
        return {
            "installment_plan_id": self.plan.id,
            "installments": 10,
            "installment_interest_amount": 8.0,
            "installment_interest_bearer": "customer",
            "installment_interest_charged_by": "provider",
        }

    def _store_values(self):
        return {
            "installment_plan_id": self.plan.id,
            "installments": 12,
            "installment_interest_amount": 10.0,
            "installment_interest_bearer": "customer",
            "installment_interest_charged_by": "merchant",
        }

    def _sync_order(
        self, payment_method, payment_values, surcharge=0.0, customer=False
    ):
        """Sync an order the way the Point of Sale does, with the payment values
        the cashier chose and the surcharge line for the interest of the store."""
        lines = [(self.product100, 1)]
        if surcharge:
            lines.append((self.surcharge_product, 1))
        order_data = self.create_ui_order_data(
            lines,
            customer=customer,
            payments=[(payment_method, 100.0 + surcharge)],
        )
        if surcharge:
            line = order_data["lines"][1][2]
            line.update(
                {
                    "price_unit": surcharge,
                    "price_subtotal": surcharge,
                    "price_subtotal_incl": surcharge,
                }
            )
            order_data["amount_total"] += surcharge
            order_data["amount_paid"] = order_data["amount_total"]
        order_data["payment_ids"][0][2].update(payment_values)
        result = self.env["pos.order"].sync_from_ui([order_data])
        return self.env["pos.order"].browse(result["pos.order"][0]["id"])

    def test_surcharge_product_is_a_special_product_of_the_config(self):
        self.assertEqual(
            self.config.installment_surcharge_product_id, self.surcharge_product
        )
        self.assertIn(self.surcharge_product, self.config._get_special_products())

    def test_plans_and_special_product_are_loaded_in_the_pos(self):
        other_method = self.env["pos.payment.method"].create(
            {"name": "Not in the shop"}
        )
        plan_model = self.env["payment.installment.plan"]
        plan_model.create(
            {
                "name": "Method not in the config",
                "currency_id": self.company_currency.id,
                "pos_payment_method_ids": [Command.set(other_method.ids)],
            }
        )
        plan_model.create(
            {
                "name": "Another currency",
                "currency_id": self.other_currency.id,
                "pos_payment_method_ids": [Command.set(self.bank_pm1.ids)],
            }
        )
        plan_model.create(
            {
                "name": "Archived",
                "active": False,
                "currency_id": self.company_currency.id,
                "pos_payment_method_ids": [Command.set(self.bank_pm1.ids)],
            }
        )
        data = self.pos_session.load_data([])
        self.assertEqual(
            [plan["id"] for plan in data["payment.installment.plan"]["data"]],
            self.plan.ids,
        )
        self.assertEqual(
            {
                line["installments"]
                for line in data["payment.installment.plan.line"]["data"]
            },
            {3, 10, 12},
        )
        self.assertIn(
            self.surcharge_product.id,
            [product["id"] for product in data["product.product"]["data"]],
        )
        self.assertEqual(
            data["pos.config"]["data"][0]["installment_surcharge_product_id"],
            self.surcharge_product.id,
        )

    def test_interest_of_the_issuer_is_registered_and_the_order_is_not_changed(self):
        order = self._sync_order(
            self.bank_pm1,
            {
                **self._issuer_values(),
                "payment_ref_no": "123456",
                "payment_method_authcode": "A1B2C3",
                "card_brand": "Visa",
            },
        )
        payment = order.payment_ids
        self.assertEqual(order.amount_total, 100.0)
        self.assertEqual(len(order.lines), 1)
        self.assertEqual(payment.amount, 100.0)
        self.assertEqual(payment.installment_plan_id, self.plan)
        self.assertEqual(payment.installments, 10)
        self.assertEqual(payment.installment_interest_amount, 8.0)
        self.assertEqual(payment.installment_interest_bearer, "customer")
        self.assertEqual(payment.installment_interest_charged_by, "provider")
        self.assertEqual(
            (
                payment.payment_ref_no,
                payment.payment_method_authcode,
                payment.card_brand,
            ),
            ("123456", "A1B2C3", "Visa"),
        )
        self.assertEqual(payment._get_installment_base_amount(), 100.0)

    def test_interest_of_the_store_is_a_line_of_the_order(self):
        order = self._sync_order(self.bank_pm1, self._store_values(), surcharge=10.0)
        payment = order.payment_ids
        self.assertEqual(order.amount_total, 110.0)
        self.assertEqual(order.amount_paid, 110.0)
        self.assertEqual(
            order.lines.filtered(
                lambda line: line.product_id == self.surcharge_product
            ).price_subtotal_incl,
            10.0,
        )
        self.assertEqual(payment.amount, 110.0)
        self.assertEqual(payment.installment_interest_charged_by, "merchant")
        self.assertEqual(payment._get_installment_base_amount(), 100.0)

    def test_installments_the_plan_does_not_offer_are_refused(self):
        order = self._sync_order(self.bank_pm1, self._issuer_values())
        payment = order.payment_ids
        with self.assertRaises(ValidationError):
            with self.cr.savepoint():
                payment.write({"installments": 5})

    def test_interest_that_is_not_the_plan_interest_is_refused(self):
        order = self._sync_order(self.bank_pm1, self._issuer_values())
        payment = order.payment_ids
        with self.assertRaises(ValidationError):
            with self.cr.savepoint():
                payment.write({"installment_interest_amount": 20.0})
        with self.assertRaises(ValidationError):
            with self.cr.savepoint():
                payment.write({"installment_interest_charged_by": "merchant"})

    def _notes(self, order):
        return "".join(order.message_ids.mapped("body"))

    def test_plan_changed_after_the_sale_does_not_refuse_the_order(self):
        """The sale happened: the order is accepted with the values of the
        counter and the difference is told on it."""
        self.plan.line_ids.filtered(lambda line: line.installments == 10).unlink()
        order = self._sync_order(self.bank_pm1, self._issuer_values())
        payment = order.payment_ids
        self.assertEqual(payment.installments, 10)
        self.assertEqual(payment.installment_interest_amount, 8.0)
        self.assertIn("does not offer 10 installments", self._notes(order))
        self.assertIn("accepted", self._notes(order))
        with self.assertRaises(ValidationError):
            with self.cr.savepoint():
                payment.write({"installment_interest_amount": 9.0})

    def test_order_with_matching_installments_has_no_note(self):
        order = self._sync_order(self.bank_pm1, self._issuer_values())
        self.assertNotIn("do not match", self._notes(order))
        self.assertFalse(order.payment_ids._get_installment_divergence())

    def test_installments_without_plan_are_told_not_ignored(self):
        values = {**self._issuer_values(), "installment_plan_id": False}
        order = self._sync_order(self.bank_pm1, values)
        self.assertIn("without an installment plan", self._notes(order))
        with self.assertRaises(ValidationError):
            with self.cr.savepoint():
                order.payment_ids.write({"installments": 5})

    def test_plan_of_another_payment_method_is_told(self):
        order = self._sync_order(self.cash_pm1, self._issuer_values())
        self.assertIn("is not the one of the payment method", self._notes(order))

    def test_interest_of_the_store_needs_the_surcharge_product(self):
        self.config.installment_surcharge_product_id = False
        order = self._sync_order(self.bank_pm1, self._store_values(), surcharge=10.0)
        self.assertIn("does not offer 12 installments", self._notes(order))
        plan = self.plan
        self.assertNotIn(
            12,
            [
                option["installments"]
                for option in plan._get_pos_options(
                    100.0, self.company_currency, allow_surcharge=False
                )
            ],
        )

    def test_post_init_hook_gives_the_product_to_the_configurations(self):
        self.config.installment_surcharge_product_id = False
        post_init_hook(self.env)
        self.assertEqual(
            self.config.installment_surcharge_product_id, self.surcharge_product
        )

    def test_special_products_of_every_configuration(self):
        product = self.create_product("Other surcharge", self.categ_basic, 0, 0)
        self.config.installment_surcharge_product_id = product
        special = self.env["pos.config"]._get_special_products()
        self.assertIn(product, special)
        self.assertIn(self.surcharge_product, special)

    def test_unset_installments_are_one(self):
        order = self._sync_order(
            self.bank_pm1,
            {"installments": False, "installment_plan_id": False},
        )
        payment = order.payment_ids
        self.assertEqual(payment.installments, 1)
        payment.write({"installments": False})
        self.assertEqual(payment.installments, 1)

    def test_card_data_of_a_payment_without_installments(self):
        order = self._sync_order(self.bank_pm1, {"card_brand": "Unknown brand"})
        payment = order.payment_ids
        self.assertFalse(payment._get_card_brand_method())
        self.assertEqual(payment._get_account_payment_installment_values(), {})

    def test_split_payment_gives_the_installments_to_the_accounting_payment(self):
        order = self._sync_order(
            self.bank_split_pm1,
            {
                **self._store_values(),
                "payment_ref_no": "123456",
                "payment_method_authcode": "A1B2C3",
                "card_brand": "Visa",
            },
            surcharge=10.0,
            customer=self.customer,
        )
        self.assertEqual(order.session_id, self.config.current_session_id)
        session = order.session_id
        session.post_closing_cash_details(0)
        session.close_session_from_ui()
        account_payment = session.bank_payment_ids.filtered(
            lambda payment: payment.pos_payment_method_id == self.bank_split_pm1
        )
        self.assertEqual(len(account_payment), 1)
        self.assertEqual(account_payment.amount, 110.0)
        self.assertEqual(account_payment.installments, 12)
        self.assertEqual(account_payment.installment_interest_amount, 10.0)
        self.assertEqual(account_payment.installment_interest_bearer, "customer")
        self.assertEqual(account_payment.installment_interest_charged_by, "merchant")
        self.assertEqual(
            account_payment.card_brand_id, self.env.ref("payment.payment_method_visa")
        )
        self.assertEqual(account_payment.acquirer_reference, "123456")
        self.assertEqual(account_payment.authorization_code, "A1B2C3")
