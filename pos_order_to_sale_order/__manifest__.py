# Copyright (C) 2017 - Today: GRAP (http://www.grap.coop)
# @author: Sylvain LE GAL (https://twitter.com/legalsylvain)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

{
    "name": "PoS Order To Sale Order",
    "version": "20.0.1.0.0",
    "author": "GRAP,Odoo Community Association (OCA)",
    "category": "Point Of Sale",
    "license": "AGPL-3",
    "depends": ["point_of_sale", "sale_stock"],
    "maintainers": ["legalsylvain"],
    "development_status": "Production/Stable",
    "website": "https://github.com/OCA/pos",
    "data": [
        "security/ir.model.access.csv",
        "views/view_res_config_settings.xml",
        "views/view_sale_order.xml",
        "views/view_pos_session.xml",
        "views/view_pos_shop_sale_report.xml",
    ],
    "assets": {
        "point_of_sale._assets_pos": [
            "pos_order_to_sale_order/static/src/utils/create_sale_order_from_pos.esm.js",
            "pos_order_to_sale_order/static/src/app/models/data_service_options.esm.js",
            "pos_order_to_sale_order/static/src/app/utils/order_payment_validation.esm.js",
            "pos_order_to_sale_order/static/src/app/services/pos_store.esm.js",
            "pos_order_to_sale_order/static/src/app/screens/feedback_screen/feedback_screen.esm.js",
            "pos_order_to_sale_order/static/src/app/screens/feedback_screen/feedback_screen.xml",
            "pos_order_to_sale_order/static/src/components/control_buttons/control_buttons.esm.js",
            "pos_order_to_sale_order/static/src/components/control_buttons/control_buttons.xml",
            "pos_order_to_sale_order/static/src/components/create_order_button/create_order_button.esm.js",
            "pos_order_to_sale_order/static/src/components/create_order_button/create_order_button.xml",
            "pos_order_to_sale_order/static/src/components/create_order_popup/create_order_popup.esm.js",
            "pos_order_to_sale_order/static/src/components/create_order_popup/create_order_popup.xml",
        ],
        "web.assets_tests": [
            "pos_order_to_sale_order/static/tests/tours/**/*",
        ],
    },
    "installable": True,
}
