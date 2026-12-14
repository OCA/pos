# Copyright 2026 BINHEX Systems Solutions S.L. (https://www.binhex.es)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

{
    "name": "Point of Sale - Update Sale Order On Settlement",
    "summary": "Settle sale orders in the Point of Sale with the quantities "
    "actually charged, linking the products added during the settlement",
    "version": "16.0.1.0.0",
    "category": "Sales/Point of Sale",
    "license": "AGPL-3",
    "author": "BINHEX Systems Solutions S.L., Odoo Community Association (OCA)",
    "website": "https://github.com/OCA/pos",
    "development_status": "Alpha",
    "depends": [
        "pos_sale",
        "sale_stock",
    ],
    "data": [
        "security/pos_sale_order_update_groups.xml",
        "security/ir.model.access.csv",
        "security/pos_sale_order_update_security.xml",
        "views/res_config_settings_views.xml",
        "views/pos_order_views.xml",
    ],
    "assets": {
        "point_of_sale.assets": [
            "pos_sale_order_update/static/src/js/**/*.js",
            "pos_sale_order_update/static/src/xml/**/*.xml",
            "pos_sale_order_update/static/src/scss/**/*.scss",
        ],
    },
    "installable": True,
}
