# Copyright 2026 Tecnativa - Víctor Martínez
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import api, models


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    # TODO: Delete if merged https://github.com/odoo/odoo/pull/253333
    def _compute_qty_delivered(self):
        self = self.with_context(pos_sale_picking_keep_skip_pos_qty=True)
        return super()._compute_qty_delivered()

    def _get_qty_procurement(self, previous_product_uom_qty=False):
        # The PoS doesn't create pickings, so its quantities are still to be
        # delivered by the SO pickings and must not be counted as procured
        self = self.with_context(pos_sale_picking_keep_skip_pos_qty=True)
        return super()._get_qty_procurement(previous_product_uom_qty)

    @api.model
    def _convert_qty(self, sale_line, qty, direction):
        if self.env.context.get("pos_sale_picking_keep_skip_pos_qty"):
            return 0
        return super()._convert_qty(sale_line=sale_line, qty=qty, direction=direction)
