# Copyright 2025 Binhex - Adasat Torres de León
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import Command
from odoo.tests import new_test_user, tagged
from odoo.tests.common import HttpCase

from odoo.addons.point_of_sale.tests.test_frontend import TestPointOfSaleHttpCommon


@tagged("post_install", "-at_install")
class TestPosHRAccessRight(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.main_pos_config = cls.env.ref("point_of_sale.pos_config_main")
        cls.company_id = cls.env.ref("base.main_company")
        cls.env = cls.env(context={"company_id": cls.company_id.id})
        cls.admin = cls.env.ref("base.user_admin")
        cls.user = new_test_user(
            cls.env,
            name="Test User",
            login="test_user",
            groups="base.group_user,pos_access_right.group_negative_qty,"
            "pos_access_right.group_discount",
        )
        cls.user2 = new_test_user(
            cls.env,
            name="Test User 2",
            login="test_user_2",
            groups="base.group_user,pos_access_right.group_change_unit_price,"
            "pos_access_right.group_multi_order",
        )
        cls.user3 = new_test_user(
            cls.env,
            name="Test User 3",
            login="test_user_3",
            groups="base.group_user,pos_access_right.group_delete_order,"
            "pos_access_right.group_payment",
        )
        cls.emp = cls.env["hr.employee"].create(
            {
                "name": "Test Employee",
                "company_id": cls.company_id.id,
                "user_id": cls.user.id,
            }
        )
        cls.emp2 = cls.env["hr.employee"].create(
            {
                "name": "Test Employee 2",
                "company_id": cls.company_id.id,
                "user_id": cls.user2.id,
            }
        )
        cls.emp3 = cls.env["hr.employee"].create(
            {
                "name": "Test Employee 3",
                "company_id": cls.company_id.id,
                "user_id": cls.user3.id,
            }
        )
        cls.emp4 = cls.env["hr.employee"].create(
            {
                "name": "Test Employee 4",
                "company_id": cls.company_id.id,
            }
        )
        cls.main_pos_config.write(
            {
                "module_pos_hr": True,
                "basic_employee_ids": [
                    Command.set([cls.emp.id, cls.emp2.id, cls.emp3.id, cls.emp4.id])
                ],
            }
        )
        cls.pos_session_id = cls.env["pos.session"].create(
            {"user_id": cls.admin.id, "config_id": cls.main_pos_config.id}
        )

    def _load_employee_data(self):
        config = self.main_pos_config
        data = {
            "pos.config": {
                "data": [
                    {
                        "id": config.id,
                        "group_pos_manager_id": config.group_pos_manager_id.id,
                        "advanced_employee_ids": config.advanced_employee_ids.ids,
                    }
                ]
            }
        }
        result = self.env["hr.employee"]._load_pos_data(data)
        return {employee["id"]: employee for employee in result["data"]}

    def test_load_pos_data_flags(self):
        """The cashier (employee) access-right flags are exposed to the PoS."""
        by_id = self._load_employee_data()

        # emp -> user with negative_qty + discount
        emp = by_id[self.emp.id]
        self.assertTrue(emp["hasGroupNegativeQty"])
        self.assertTrue(emp["hasGroupDiscount"])
        self.assertFalse(emp["hasGroupPayment"])
        self.assertFalse(emp["hasGroupPriceControl"])
        self.assertFalse(emp["hasGroupMultiOrder"])
        self.assertFalse(emp["hasGroupDeleteOrder"])

        # emp2 -> user with change_unit_price + multi_order
        emp2 = by_id[self.emp2.id]
        self.assertTrue(emp2["hasGroupPriceControl"])
        self.assertTrue(emp2["hasGroupMultiOrder"])
        self.assertFalse(emp2["hasGroupDiscount"])
        self.assertFalse(emp2["hasGroupPayment"])

        # emp3 -> user with delete_order + payment
        emp3 = by_id[self.emp3.id]
        self.assertTrue(emp3["hasGroupDeleteOrder"])
        self.assertTrue(emp3["hasGroupPayment"])
        self.assertFalse(emp3["hasGroupNegativeQty"])
        self.assertFalse(emp3["hasGroupMultiOrder"])

        # emp4 -> no linked user: falls back to the current user, so its
        # flags must mirror that user's groups, as in 16.0.
        emp4 = by_id[self.emp4.id]
        config = self.main_pos_config
        groups = self.env.user.groups_id
        self.assertEqual(emp4["hasGroupPayment"], config.group_payment_id in groups)
        self.assertEqual(emp4["hasGroupDiscount"], config.group_discount_id in groups)
        self.assertEqual(
            emp4["hasGroupNegativeQty"], config.group_negative_qty_id in groups
        )
        self.assertEqual(
            emp4["hasGroupPriceControl"], config.group_change_unit_price_id in groups
        )
        self.assertEqual(
            emp4["hasGroupMultiOrder"], config.group_multi_order_id in groups
        )
        self.assertEqual(
            emp4["hasGroupDeleteOrder"], config.group_delete_order_id in groups
        )


@tagged("post_install", "-at_install")
class TestDeleteOrderButton(TestPointOfSaleHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        delete_order_group = cls.env.ref("pos_access_right.group_delete_order")
        cls.pos_user.write({"groups_id": [Command.link(delete_order_group.id)]})
        cashier_user = new_test_user(
            cls.env,
            login="cashier_no_delete",
            name="Cashier No Delete",
            groups="base.group_user",
        )
        cls.emp_no_delete = cls.env["hr.employee"].create(
            {
                "name": "Cashier No Delete",
                "company_id": cls.env.company.id,
                "user_id": cashier_user.id,
            }
        )
        cls.main_pos_config.write(
            {
                "module_pos_hr": True,
                "basic_employee_ids": [Command.set([cls.emp_no_delete.id])],
                "advanced_employee_ids": [Command.set([])],
            }
        )

    def _start_tour(self, tour_name):
        self.main_pos_config.with_user(self.pos_user).open_ui()
        self.start_tour(
            "/pos/ui?config_id=%d" % self.main_pos_config.id,
            tour_name,
            login="pos_user",
        )

    def test_bin_hidden_for_cashier_without_right(self):
        self._start_tour("PosHRAccessRightCashierHidden")

    def test_decimal_quantity_without_delete_order_line(self):
        self._start_tour("PosHRAccessRightDecimalQuantity")

    def test_price_barcode_without_price_control(self):
        self._start_tour("PosHRAccessRightPriceBarcode")

    def test_cancel_orders_without_delete_order(self):
        self._start_tour("PosHRAccessRightCancelOrders")

    def test_mobile_pay_without_payment_right(self):
        self.browser_size = "375x667"
        self.touch_enabled = True
        self._start_tour("PosHRAccessRightMobilePayment")

    def test_delete_line_follows_active_cashier(self):
        delete_line_group = self.env.ref("pos_access_right.group_delete_order_line")
        self.pos_user.write({"groups_id": [Command.link(delete_line_group.id)]})
        cashier_with_line = new_test_user(
            self.env,
            login="cashier_delete_line",
            name="Cashier With Delete Line",
            groups="base.group_user,pos_access_right.group_delete_order_line",
        )
        emp_with_line = self.env["hr.employee"].create(
            {
                "name": "Cashier With Delete Line",
                "company_id": self.env.company.id,
                "user_id": cashier_with_line.id,
            }
        )
        self.main_pos_config.write(
            {"basic_employee_ids": [Command.link(emp_with_line.id)]}
        )
        self._start_tour("PosHRAccessRightDeleteLineCashier")
