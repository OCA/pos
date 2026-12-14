# Copyright 2026 BINHEX Systems Solutions S.L. (https://www.binhex.es)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command, models
from odoo.tools import float_round

from .pos_order_line import PAID_POS_ORDER_STATES


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    def _pos_settle_get_charged_pos_lines(self, pos_order):
        """PoS lines charging this line, including those of standard pos_sale
        settlements made before the module was installed."""
        self.ensure_one()
        return self.sudo().pos_order_line_ids.filtered(
            lambda pos_line: pos_line._sale_settle_is_charged(pos_order)
        )

    def _pos_settle_get_charged_qty(self, pos_order, scope="all", uom=None):
        """Charged quantity, rounded once on the total.

        :param scope: "all", "before" (other paid orders) or "ticket"
            (``pos_order`` only).
        :param uom: unit of the result; the sale order line unit by default.
        """
        self.ensure_one()
        pos_lines = self._pos_settle_get_charged_pos_lines(pos_order)
        if scope == "before":
            pos_lines = pos_lines.filtered(lambda pl: pl.order_id != pos_order)
        elif scope == "ticket":
            pos_lines = pos_lines.filtered(lambda pl: pl.order_id == pos_order)
        # PoS quantities are in the unit of the product.
        qty = sum(pos_lines.mapped("qty"))
        target_uom = uom or self.product_uom
        qty = self.product_id.uom_id._compute_quantity(qty, target_uom, round=False)
        return float_round(qty, precision_rounding=target_uom.rounding)

    def _pos_settle_write_quantity(self, quantity):
        """Write the quantity keeping the agreed price and discount: they are
        computed fields depending on the quantity, recomputed from the
        pricelist while the line is not invoiced."""
        self.ensure_one()
        self.with_context(skip_procurement=True).write(
            {
                "product_uom_qty": quantity,
                "price_unit": self.price_unit,
                "discount": self.discount,
            }
        )

    def _pos_settle_split(self, quantity, price, discount):
        """New line of the same sale order for what is charged with other
        price or discount (in the unit of measure of this line); delivered by
        the Point of Sale, so without procurement."""
        self.ensure_one()
        return self.with_context(skip_procurement=True).create(
            {
                "order_id": self.order_id.id,
                "sequence": self.sequence,
                "product_id": self.product_id.id,
                "name": self.name,
                "product_uom": self.product_uom.id,
                "product_uom_qty": quantity,
                "price_unit": price,
                "discount": discount,
                "tax_id": [Command.set(self.tax_id.ids)],
            }
        )

    def _pos_settle_get_down_payment_balance(self, exclude_pos_order):
        """Down payment amount still available on this line in the PoS, with
        the same base as pos_sale's ``_compute_amount_unpaid``: signed
        ``price_subtotal_incl`` of the linked lines of paid orders."""
        self.ensure_one()
        pos_lines = self.sudo().pos_order_line_ids.filtered(
            lambda pos_line: pos_line.order_id != exclude_pos_order
            and pos_line.order_id.state in PAID_POS_ORDER_STATES
        )
        return sum(pos_lines.mapped("price_subtotal_incl"))
