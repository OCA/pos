# Copyright (C) 2023-Today Level Prime Srl (<http://www.levelprime.com>)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

{
    "name": "Point of Sale Require Invoice",
    "version": "19.0.1.0.0",
    "category": "Point Of Sale",
    "summary": "Point of Sale Require Invoice",
    "author": "Roberto Fichera, Odoo Community Association (OCA)",
    "maintainers": ["robyf70"],
    "website": "https://github.com/OCA/pos",
    "license": "AGPL-3",
    "depends": ["point_of_sale"],
    "data": ["views/res_config_settings_view.xml"],
    "assets": {
        "point_of_sale._assets_pos": [
            "pos_invoice_required/static/src/js/order_payment_validation.esm.js",
            "pos_invoice_required/static/src/js/payment_screen.esm.js",
            "pos_invoice_required/static/src/js/pos_order.esm.js",
            "pos_invoice_required/static/src/js/pos_store.esm.js",
        ],
        "web.assets_tests": [
            "pos_invoice_required/static/tests/tours/**/*",
        ],
    },
    "installable": True,
}
