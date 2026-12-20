# Copyright (C) 2023-Today: GRAP (<http://www.grap.coop/>)
# @author: Sylvain LE GAL
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

{
    "name": "Point of Sale - Product Color",
    "summary": "Allows to configure at the product level,"
    " a color that will be used to display products"
    " in the Point of sale",
    "version": "16.0.1.0.0",
    "category": "Point of Sale",
    "author": "GRAP, Odoo Community Association (OCA)",
    "website": "https://github.com/OCA/pos",
    "license": "AGPL-3",
    "maintainers": ["legalsylvain"],
    "depends": ["point_of_sale"],
    "data": [
        "views/view_product_template.xml",
        "views/view_pos_category.xml",
    ],
    "demo": [
        "demo/pos_category.xml",
        "demo/product_template.xml",
    ],
    "assets": {
        "point_of_sale.assets": [
            "pos_product_color/static/src/ProductScreen/ProductItem.esm.js",
            "pos_product_color/static/src/ProductScreen/ProductItem.xml",
        ],
    },
    "installable": True,
}
