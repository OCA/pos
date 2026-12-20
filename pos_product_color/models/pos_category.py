# Copyright (C) 2026-Today: GRAP (<http://www.grap.coop/>)
# @author: Sylvain LE GAL
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import fields, models


class PosCategory(models.Model):
    _inherit = "pos.category"

    pos_default_product_background_color = fields.Char(
        string="Default Background Color",
        required=True,
        default="#FFFFFF",
        size=7,
        help="Default backgroun-color color used in the Point of sale"
        " to display products that are in this category.",
    )
