# Copyright 2026 La Casa del Carpintero
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import Command, fields
from odoo.exceptions import UserError
from odoo.tests import tagged

from odoo.addons.point_of_sale.tests.common import CommonPosTest


@tagged("post_install", "-at_install")
class TestPosCurrencyRateDailyConfirm(CommonPosTest):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # 2 CAD per unit of the company currency: 0.5 company units per CAD.
        cls.cad = cls.setup_other_currency("CAD", rates=[("2016-12-31", 2.0)])
        cls.config = cls.pos_config_usd
        cls.cash_payment_method.currency_ids = [Command.link(cls.cad.id)]
        cls.Confirmation = cls.env["res.currency.rate.confirmation"]
        cls.cashier = cls._create_new_internal_user(
            login="cashier",
            groups="point_of_sale.group_pos_user",
            company_ids=[Command.set(cls.config.company_id.ids)],
            company_id=cls.config.company_id.id,
        )
        cls.today = fields.Date.context_today(cls.env.user)

    def _as_cashier(self):
        return self.Confirmation.with_user(self.cashier)

    def _confirmation(self):
        return self.Confirmation._get_for(
            self.config.company_id, self.cad, self.today, create=False
        )

    def test_the_rates_of_the_point_of_sale(self):
        rates = self._as_cashier().pos_rates_of_the_day(self.config.id)
        self.assertEqual(len(rates), 1)
        rate = rates[0]
        self.assertEqual(rate["currency_id"], self.cad.id)
        self.assertEqual(rate["state"], "pending")
        self.assertAlmostEqual(rate["suggested_rate"], 0.5)
        self.assertAlmostEqual(rate["pos_rate"], 2.0)

    def test_the_cashier_sets_their_rate(self):
        result = self._as_cashier().pos_confirm_rate_of_the_day(
            self.config.id, self.cad.id, 0.45
        )
        self.assertAlmostEqual(result["rate"], 1 / 0.45)
        confirmation = self._confirmation()
        self.assertEqual(confirmation.state, "confirmed")
        self.assertEqual(confirmation.source, "own")
        self.assertEqual(confirmation.origin, "pos")
        self.assertEqual(confirmation.confirmed_by_id, self.cashier)

    def test_the_cashier_accepts_the_suggested_rate(self):
        result = self._as_cashier().pos_confirm_rate_of_the_day(
            self.config.id, self.cad.id
        )
        self.assertAlmostEqual(result["rate"], 2.0)
        self.assertEqual(self._confirmation().source, "existing")

    def test_a_decided_day_is_not_changed_from_the_point_of_sale(self):
        self._as_cashier().pos_confirm_rate_of_the_day(self.config.id, self.cad.id)
        with self.assertRaises(UserError):
            self._as_cashier().pos_confirm_rate_of_the_day(
                self.config.id, self.cad.id, 0.45
            )

    def test_a_mistyped_rate_is_refused(self):
        with self.assertRaises(UserError):
            self._as_cashier().pos_confirm_rate_of_the_day(
                self.config.id, self.cad.id, 0.05
            )
        self.assertNotEqual(self._confirmation().state, "confirmed")

    def test_only_the_currencies_of_the_point_of_sale(self):
        other = self.setup_other_currency("GBP", rates=[("2016-12-31", 0.8)])
        with self.assertRaises(UserError):
            self._as_cashier().pos_confirm_rate_of_the_day(
                self.config.id, other.id, 1.25
            )
