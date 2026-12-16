# Copyright 2024 Camptocamp (https://www.camptocamp.com).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

{
    "name": "POS Reset to Default PoS Category",
    "summary": "When creating new PoS order"
    " allways set as the current pos category, the one defined"
    " in the PoS config.",
    "version": "16.0.1.0.0",
    "category": "Point of Sale",
    "author": "GRAP, Odoo Community Association (OCA)",
    "website": "https://github.com/OCA/pos",
    "license": "AGPL-3",
    "depends": ["point_of_sale"],
    "installable": True,
    "assets": {
        "point_of_sale.assets": [
            "pos_reset_default_pos_category/static/src/js/**/*.js",
        ],
    },
}
