from odoo.fields import Command
from odoo.tests import new_test_user, tagged

from odoo.addons.base.tests.common import BaseCommon
from odoo.addons.point_of_sale.tests.common import TestPoSCommon


class TestUserRestriction(BaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pos_user = new_test_user(
            cls.env,
            login="pos_user",
            groups="point_of_sale.group_pos_user",
        )
        cls.pos_manager = new_test_user(
            cls.env,
            login="pos_manager",
            groups="point_of_sale.group_pos_manager",
        )
        cls.pos_user_assigned_pos = new_test_user(
            cls.env,
            login="pos_user_assigned_pos",
            groups="pos_user_restriction.group_assigned_points_of_sale_user",
        )
        cls.pos_manager_assigned_pos = new_test_user(
            cls.env,
            login="pos_manager_assigned_pos",
            groups="pos_user_restriction.group_assigned_points_of_sale_manager",
        )
        cls.pos_config_main = cls.env.ref("point_of_sale.pos_config_main")
        cls.pos_config_model = cls.env["pos.config"]

    def test_access_pos(self):
        # Restricted POS manager implies standard POS administrator rights
        self.assertTrue(
            self.pos_manager_assigned_pos.has_group("point_of_sale.group_pos_manager")
        )
        # assigned_user_ids is not set: all users can read
        for user in (
            self.pos_user,
            self.pos_manager,
            self.pos_user_assigned_pos,
            self.pos_manager_assigned_pos,
        ):
            pos_configs = self.pos_config_model.with_user(user.id).search(
                [
                    (
                        "id",
                        "=",
                        self.pos_config_main.id,
                    )  # for tests to pass if pos_restaurant is installed
                ]
            )
            self.assertTrue(pos_configs)

        self.pos_config_main.assigned_user_ids = [
            Command.set(
                (self.pos_user_assigned_pos | self.pos_manager_assigned_pos).ids
            )
        ]
        # assigned_user_ids includes restricted users: everyone can read
        for user in (
            self.pos_user,
            self.pos_manager,
            self.pos_user_assigned_pos,
            self.pos_manager_assigned_pos,
        ):
            pos_configs = self.pos_config_model.with_user(user.id).search(
                [("id", "=", self.pos_config_main.id)]
            )
            self.assertTrue(pos_configs)

        self.pos_config_main.assigned_user_ids = [Command.set(self.pos_user.ids)]
        # assigned_user_ids is set with pos_user: unrestricted users can read,
        # restricted user and restricted manager cannot
        for user in (self.pos_user, self.pos_manager):
            pos_configs = self.pos_config_model.with_user(user.id).search(
                [("id", "=", self.pos_config_main.id)]
            )
            self.assertTrue(pos_configs)
        for user in (self.pos_user_assigned_pos, self.pos_manager_assigned_pos):
            pos_configs = self.pos_config_model.with_user(user.id).search(
                [("id", "=", self.pos_config_main.id)]
            )
            self.assertFalse(pos_configs)

        self.assigned_group = self.env.ref(
            "pos_user_restriction.group_assigned_points_of_sale_user"
        )
        self.assertEqual(self.assigned_group, self.pos_config_main.group_pos_user_id)


@tagged("post_install", "-at_install")
class TestUserRestrictionRecords(TestPoSCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pos_user = new_test_user(
            cls.env,
            login="pos_user_records",
            groups="point_of_sale.group_pos_user",
        )
        cls.pos_manager = new_test_user(
            cls.env,
            login="pos_manager_records",
            groups="point_of_sale.group_pos_manager",
        )
        cls.pos_user_assigned = new_test_user(
            cls.env,
            login="pos_user_assigned_records",
            groups="pos_user_restriction.group_assigned_points_of_sale_user",
        )
        cls.pos_manager_assigned = new_test_user(
            cls.env,
            login="pos_manager_assigned_records",
            groups="pos_user_restriction.group_assigned_points_of_sale_manager",
        )
        cls.config = cls.basic_config

    def _assert_records_visibility(self, user, checks, expected):
        for model_name, domain in checks:
            found = self.env[model_name].with_user(user).search(domain)
            if expected:
                self.assertTrue(found, f"{user.login} should see {model_name}")
            else:
                self.assertFalse(found, f"{user.login} should not see {model_name}")

    def test_order_line_payment_and_manager_restriction(self):
        product = self.env["product.product"].create(
            {
                "name": "POS Restriction Product",
                "available_in_pos": True,
                "list_price": 100,
            }
        )
        session = self.open_new_session()
        order = self.env["pos.order"].create(
            {
                "company_id": self.env.company.id,
                "session_id": session.id,
                "partner_id": self.env.user.partner_id.id,
                "lines": [
                    Command.create(
                        {
                            "name": "Restriction/0001",
                            "product_id": product.id,
                            "price_unit": 100,
                            "qty": 1.0,
                            "price_subtotal": 100,
                            "price_subtotal_incl": 100,
                        }
                    )
                ],
                "amount_tax": 0.0,
                "amount_total": 100,
                "amount_paid": 0.0,
                "amount_return": 0.0,
                "last_order_preparation_change": "{}",
            }
        )
        make_payment = (
            self.env["pos.make.payment"]
            .with_context(active_ids=[order.id], active_id=order.id)
            .create({"amount": 100})
        )
        make_payment.with_context(active_id=order.id).check()
        self.env.flush_all()

        order_line = order.lines[:1]
        payment = order.payment_ids[:1]
        self.assertTrue(order_line)
        self.assertTrue(payment)

        checks = [
            ("pos.config", [("id", "=", self.config.id)]),
            ("pos.session", [("id", "=", session.id)]),
            ("pos.order", [("id", "=", order.id)]),
            ("pos.order.line", [("id", "=", order_line.id)]),
            ("pos.payment", [("id", "=", payment.id)]),
            ("report.pos.order", [("order_id", "=", order.id)]),
        ]

        # Assigned to pos_user only: restricted user and restricted manager are blocked
        self.config.assigned_user_ids = [Command.set(self.pos_user.ids)]
        for user in (self.pos_user, self.pos_manager):
            self._assert_records_visibility(user, checks, expected=True)
        for user in (self.pos_user_assigned, self.pos_manager_assigned):
            self._assert_records_visibility(user, checks, expected=False)

        # Assigned to restricted user and restricted manager: both can see all records
        self.config.assigned_user_ids = [
            Command.set((self.pos_user_assigned | self.pos_manager_assigned).ids)
        ]
        for user in (
            self.pos_user,
            self.pos_manager,
            self.pos_user_assigned,
            self.pos_manager_assigned,
        ):
            self._assert_records_visibility(user, checks, expected=True)
