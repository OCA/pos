from odoo.tests import TransactionCase, new_test_user, tagged

from odoo.addons.point_of_sale.tests.test_frontend import TestPointOfSaleHttpCommon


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


@tagged("post_install", "-at_install")
class TestDeleteOrderButton(TestPointOfSaleHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        pos_user_group = cls.env.ref("point_of_sale.group_pos_user")
        # Remove the demo implications so the user lacks every extra right.
        for name in (
            "payment discount change_unit_price negative_qty "
            "multi_order delete_order delete_order_line"
        ).split():
            group = cls.env.ref(f"pos_access_right.group_{name}")
            if group in pos_user_group.implied_ids:
                pos_user_group.write({"implied_ids": [(3, group.id)]})
        cls.pos_no_delete = new_test_user(
            cls.env,
            login="pos_no_delete",
            name="POS No Delete",
            groups="base.group_user,point_of_sale.group_pos_user",
        )

    def _start_tour(self, tour_name):
        self.main_pos_config.with_user(self.pos_no_delete).open_ui()
        self.start_tour(
            "/pos/ui?config_id=%d" % self.main_pos_config.id,
            tour_name,
            login="pos_no_delete",
        )

    def test_delete_order_bin_hidden_without_right(self):
        self._start_tour("PosAccessRightDeleteOrderHidden")

    def test_decimal_quantity_without_delete_order_line(self):
        self._start_tour("PosAccessRightDecimalQuantity")

    def test_price_barcode_without_price_control(self):
        self._start_tour("PosAccessRightPriceBarcode")

    def test_cancel_orders_without_delete_order(self):
        self._start_tour("PosAccessRightCancelOrders")

    def test_mobile_pay_without_payment_right(self):
        self.browser_size = "375x667"
        self.touch_enabled = True
        self._start_tour("PosAccessRightMobilePayment")
