from odoo.tests import TransactionCase


class TestUserRestriction(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(
            context=dict(
                cls.env.context,
                tracking_disable=True,
                no_reset_password=True,
            )
        )
        cls.pos_user = cls.env["res.users"].create(
            {
                "login": "pos_user",
                "name": "pos_user",
                "groups_id": [
                    (
                        6,
                        0,
                        [
                            cls.env.ref("base.group_user").id,
                            cls.env.ref("point_of_sale.group_pos_user").id,
                        ],
                    )
                ],
            }
        )
        cls.flag_user = cls.env["res.users"].create(
            {
                "login": "flag_user",
                "name": "flag_user",
                "groups_id": [(6, 0, [cls.env.ref("base.group_user").id])],
            }
        )
        cls.pos_config_main = cls.env.ref("point_of_sale.pos_config_main")
        cls.pos_config_model = cls.env["pos.config"]

    def test_access_pos(self):
        self.pos_config_main._compute_groups()
        self.group_negative_qty = self.env.ref("pos_access_right.group_negative_qty")
        self.assertEqual(
            self.group_negative_qty, self.pos_config_main.group_negative_qty_id
        )

        self.group_discount = self.env.ref("pos_access_right.group_discount")
        self.assertEqual(self.group_discount, self.pos_config_main.group_discount_id)

        self.group_change_unit_price = self.env.ref(
            "pos_access_right.group_change_unit_price"
        )
        self.assertEqual(
            self.group_change_unit_price,
            self.pos_config_main.group_change_unit_price_id,
        )

        self.group_multi_order = self.env.ref("pos_access_right.group_multi_order")
        self.assertEqual(
            self.group_multi_order, self.pos_config_main.group_multi_order_id
        )

        self.group_delete_order = self.env.ref("pos_access_right.group_delete_order")
        self.assertEqual(
            self.group_delete_order, self.pos_config_main.group_delete_order_id
        )

        self.group_delete_order_line = self.env.ref(
            "pos_access_right.group_delete_order_line"
        )
        self.assertEqual(
            self.group_delete_order_line,
            self.pos_config_main.group_delete_order_line_id,
        )

        self.group_payment = self.env.ref("pos_access_right.group_payment")
        self.assertEqual(self.group_payment, self.pos_config_main.group_payment_id)

    def test_load_pos_data_flags(self):
        """The extra-access-right flags are exposed to the PoS frontend."""
        config = self.pos_config_main
        config._compute_groups()
        data = {
            "pos.config": {
                "data": [
                    {
                        "id": config.id,
                        "group_pos_manager_id": config.group_pos_manager_id.id,
                    }
                ]
            }
        }
        users_model = self.env["res.users"].with_user(self.flag_user)

        result = users_model._load_pos_data(data)
        flags = result["data"][0]
        for key in (
            "hasGroupPayment",
            "hasGroupDiscount",
            "hasGroupNegativeQty",
            "hasGroupPriceControl",
            "hasGroupMultiOrder",
            "hasGroupDeleteOrder",
            "hasGroupDeleteOrderLine",
        ):
            self.assertIn(key, flags)

        # flag_user does not belong to the payment group yet.
        self.assertFalse(flags["hasGroupPayment"])

        self.env.ref("pos_access_right.group_payment").write(
            {"users": [(4, self.flag_user.id)]}
        )
        result = users_model._load_pos_data(data)
        self.assertTrue(result["data"][0]["hasGroupPayment"])
