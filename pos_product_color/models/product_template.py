# Copyright (C) 2023-Today: GRAP (<http://www.grap.coop/>)
# @author: Sylvain LE GAL
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import api, fields, models


class ProductTemplate(models.Model):
    _inherit = "product.template"

    pos_background_color = fields.Char(
        required=True,
        default="#FFFFFF",
        size=7,
        help="Color of the product in the Point of sale. Format #RRGGBB",
        compute="_compute_pos_background_color",
        store=True,
        readonly=False,
    )

    @api.depends("pos_categ_id.pos_default_product_background_color")
    def _compute_pos_background_color(self):
        for product in self.filtered(lambda x: x.pos_categ_id):
            product.pos_background_color = (
                product.pos_categ_id.pos_default_product_background_color
            )
