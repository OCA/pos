# Copyright 2026 KMEE
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.tests import TransactionCase, tagged


def summary(options):
    """What the tour of the Point of Sale compares (installment_tour.esm.js)."""
    return [
        (
            option["installments"],
            option["installment_amount"],
            option["total_amount"],
            option["interest_amount"],
            option["interest_bearer"],
            option.get("interest_charged_by", False),
        )
        for option in options
    ]


@tagged("post_install", "-at_install")
class TestInstallmentOptions(TransactionCase):
    """The rules live in Python and are ported to the JavaScript of the Point of
    Sale. The same plans and the same values are in
    static/tests/tours/installment_tour.esm.js: a rule changed on one side only
    fails on the other."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.currency = cls.env.ref("base.USD")
        plan_model = cls.env["payment.installment.plan"]
        cls.plan = plan_model.create(
            {
                "name": "Parity",
                "currency_id": cls.currency.id,
                "min_installment_amount": 5,
                "line_ids": [
                    Command.create(
                        {
                            "installments": 12,
                            "interest_percent": 10,
                            "interest_bearer": "customer",
                            "interest_charged_by": "merchant",
                        }
                    ),
                    Command.create({"installments": 3}),
                    Command.create({"installments": 10, "interest_percent": 8}),
                    Command.create(
                        {
                            "installments": 6,
                            "interest_percent": 5,
                            "interest_bearer": "company",
                        }
                    ),
                ],
            }
        )
        cls.tie_plan = plan_model.create(
            {
                "name": "Ties",
                "currency_id": cls.currency.id,
                "line_ids": [
                    Command.create({"installments": 2, "interest_percent": 5})
                ],
            }
        )

        cls.plan_without_minimum = plan_model.create(
            {
                "name": "Decimal places",
                "currency_id": cls.currency.id,
                "line_ids": [
                    Command.create({"installments": 3}),
                    Command.create({"installments": 7, "interest_percent": 8}),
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
        currency_model = cls.env["res.currency"]
        cls.currency_0 = currency_model.create(
            {"name": "ZZA", "symbol": "ZA", "rounding": 1.0}
        )
        cls.currency_3 = currency_model.create(
            {"name": "ZZB", "symbol": "ZB", "rounding": 0.001}
        )

    def test_options_of_100(self):
        self.assertEqual(
            summary(self.plan._get_pos_options(100.0, self.currency)),
            [
                (1, 100.0, 100.0, 0.0, False, False),
                (3, 33.33, 100.0, 0.0, False, False),
                (6, 16.67, 100.0, 5.0, "company", False),
                (10, 10.8, 108.0, 8.0, "customer", False),
                (12, 9.17, 110.0, 10.0, "customer", "merchant"),
            ],
        )

    def test_options_below_the_minimum_installment_are_not_offered(self):
        self.assertEqual(
            summary(self.plan._get_pos_options(30.0, self.currency)),
            [
                (1, 30.0, 30.0, 0.0, False, False),
                (3, 10.0, 30.0, 0.0, False, False),
                (6, 5.0, 30.0, 1.5, "company", False),
            ],
        )

    def test_options_of_1200(self):
        self.assertEqual(
            summary(self.plan._get_pos_options(1200.0, self.currency)),
            [
                (1, 1200.0, 1200.0, 0.0, False, False),
                (3, 400.0, 1200.0, 0.0, False, False),
                (6, 200.0, 1200.0, 60.0, "company", False),
                (10, 129.6, 1296.0, 96.0, "customer", False),
                (12, 110.0, 1320.0, 120.0, "customer", "merchant"),
            ],
        )

    def test_options_without_the_surcharge_product_leave_out_the_store(self):
        """Without the surcharge product of the configuration there is no line to
        carry the interest charged by the store."""
        self.assertEqual(
            summary(
                self.plan._get_pos_options(100.0, self.currency, allow_surcharge=False)
            ),
            [
                (1, 100.0, 100.0, 0.0, False, False),
                (3, 33.33, 100.0, 0.0, False, False),
                (6, 16.67, 100.0, 5.0, "company", False),
                (10, 10.8, 108.0, 8.0, "customer", False),
            ],
        )

    def test_currency_without_decimal_places(self):
        self.assertEqual(
            summary(
                self.plan_without_minimum._get_pos_options(1000.0, self.currency_0)
            ),
            [
                (1, 1000.0, 1000.0, 0.0, False, False),
                (3, 333.0, 1000.0, 0.0, False, False),
                (7, 154.0, 1080.0, 80.0, "customer", False),
                (12, 92.0, 1100.0, 100.0, "customer", "merchant"),
            ],
        )

    def test_currency_with_three_decimal_places(self):
        self.assertEqual(
            summary(
                self.plan_without_minimum._get_pos_options(1000.0, self.currency_3)
            ),
            [
                (1, 1000.0, 1000.0, 0.0, False, False),
                (3, 333.333, 1000.0, 0.0, False, False),
                (7, 154.286, 1080.0, 80.0, "customer", False),
                (12, 91.667, 1100.0, 100.0, "customer", "merchant"),
            ],
        )

    def test_rounding_ties_go_up(self):
        self.assertEqual(
            summary(self.tie_plan._get_pos_options(10.5, self.currency)),
            [
                (1, 10.5, 10.5, 0.0, False, False),
                (2, 5.52, 11.03, 0.53, "customer", False),
            ],
        )

    def test_pos_offers_the_options_charged_by_the_store(self):
        """Elsewhere they are only offered for a document that can take them."""
        installments = [
            option["installments"]
            for option in self.plan._get_options(100.0, self.currency)
        ]
        self.assertEqual(installments, [1, 3, 6, 10])
