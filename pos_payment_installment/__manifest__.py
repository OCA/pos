# Copyright 2026 KMEE
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
{
    "name": "Point of Sale Payment Installments",
    "summary": "Card installments, card data and store interest in the Point of Sale",
    "version": "18.0.1.0.0",
    "category": "Point of Sale",
    "author": "KMEE, Odoo Community Association (OCA)",
    "website": "https://github.com/OCA/pos",
    "license": "AGPL-3",
    "development_status": "Beta",
    "maintainers": ["mileo"],
    "post_init_hook": "post_init_hook",
    "depends": ["point_of_sale", "account_payment_installment"],
    "data": [
        "security/ir.model.access.csv",
        "data/product_data.xml",
        "views/payment_installment_plan_views.xml",
        "views/pos_payment_views.xml",
        "views/res_config_settings_views.xml",
    ],
    "assets": {
        "point_of_sale._assets_pos": [
            "pos_payment_installment/static/src/**/*",
        ],
        "web.assets_tests": [
            "pos_payment_installment/static/tests/tours/**/*",
        ],
    },
}
