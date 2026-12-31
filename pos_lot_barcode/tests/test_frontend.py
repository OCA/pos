# Part of Odoo. See LICENSE file for full copyright and licensing details.

import odoo.tests

from odoo.addons.point_of_sale.tests.test_frontend import TestPointOfSaleHttpCommon


@odoo.tests.tagged("post_install", "-at_install")
class TestLotScanning(TestPointOfSaleHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # TODO: Delete if merged https://github.com/odoo/odoo/pull/240587
        cls.pos_user.groups_id += cls.env.ref("base.group_system")
        cls.lot_product_1 = cls.env["product.product"].create(
            {
                "name": "Lot Product 1",
                "type": "consu",
                "tracking": "lot",
                "categ_id": cls.env.ref("product.product_category_all").id,
                "available_in_pos": True,
            }
        )
        cls.lot_product_2 = cls.env["product.product"].create(
            {
                "name": "Lot Product 2",
                "type": "consu",
                "tracking": "lot",
                "categ_id": cls.env.ref("product.product_category_all").id,
                "available_in_pos": True,
            }
        )
        cls.env["stock.lot"].create(
            [
                {
                    "name": "10120000515",
                    "product_id": cls.lot_product_1.id,
                    "company_id": cls.env.company.id,
                },
                {
                    "name": "10120000516",
                    "product_id": cls.lot_product_1.id,
                    "company_id": cls.env.company.id,
                },
                {
                    "name": "10120000516",
                    "product_id": cls.lot_product_2.id,
                    "company_id": cls.env.company.id,
                },
            ]
        )
        cls._make_product("Serial Product", "serial", ["10120000517", "10120000518"])
        cls._make_product("Single Lot Product", "lot", ["10120000519"], stock=5)

    def test_scan_lot_number(self):
        self.main_pos_config.with_user(self.pos_user).open_ui()
        self.start_tour(
            "/pos/ui?config_id=%d" % self.main_pos_config.id,
            "LotScanningTour",
            login="pos_user",
            timeout=60,
        )

    def test_scan_to_input_lot_number(self):
        self.main_pos_config.with_user(self.pos_user).open_ui()
        self.start_tour(
            "/pos/ui?config_id=%d" % self.main_pos_config.id,
            "LotScanningInsteadofInputTour",
            login="pos_user",
            timeout=60,
        )

    @classmethod
    def _make_product(cls, name, tracking, lots, stock=0):
        product = cls.env["product.product"].create(
            {
                "name": name,
                "type": "consu",
                "tracking": tracking,
                "is_storable": bool(stock),
                "categ_id": cls.env.ref("product.product_category_all").id,
                "available_in_pos": True,
            }
        )
        lot_records = cls.env["stock.lot"].create(
            [
                {
                    "name": lot,
                    "product_id": product.id,
                    "company_id": cls.env.company.id,
                }
                for lot in lots
            ]
        )
        if stock:
            cls.env["stock.quant"]._update_available_quantity(
                product,
                cls.main_pos_config.picking_type_id.default_location_src_id,
                stock,
                lot_id=lot_records[0],
            )

    def _run_tour(self, name):
        self.main_pos_config.with_user(self.pos_user).open_ui()
        self.start_tour(
            "/pos/ui?config_id=%d" % self.main_pos_config.id,
            name,
            login="pos_user",
            timeout=60,
        )

    def test_scan_lot_barcode_before_popup_opens(self):
        self._run_tour("LotScanningBeforePopupTour")

    def test_scan_multiple_serials_before_popup_opens(self):
        self._run_tour("LotScanningMultipleSerialsBeforePopupTour")

    def test_scan_single_existing_lot_before_popup_opens(self):
        self._run_tour("LotScanningSingleExistingLotTour")
