# Copyright 2026 BINHEX Systems Solutions S.L. (https://www.binhex.es)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models

PAID_POS_ORDER_STATES = ("paid", "done", "invoiced")


class PosOrderLine(models.Model):
    _inherit = "pos.order.line"

    sale_settle_line_id = fields.Many2one(
        comodel_name="sale.order.line",
        string="Proposed Sale Order Line",
        readonly=True,
        copy=False,
        index="btree_not_null",
        ondelete="set null",
        help="Sale order line proposed by the Point of Sale for this line while "
        "settling the sale order. It only becomes the actual link (Source Sale "
        "Order Line) once the server has validated the settlement.",
    )

    @api.model
    def _order_line_fields(self, line, session_id=None):
        result = super()._order_line_fields(line, session_id=session_id)
        vals = result[2]
        if vals.get("sale_settle_line_id"):
            # Never trust the identifier sent by the Point of Sale: keep it
            # only if the line exists; the settlement validates the rest.
            line_id = vals["sale_settle_line_id"]
            sale_line = self.env["sale.order.line"]
            if isinstance(line_id, int):
                sale_line = sale_line.sudo().browse(line_id).exists()
            vals["sale_settle_line_id"] = sale_line.id
        return result

    def _sale_settle_is_charged(self, pos_order):
        """Return whether this line counts as charged for its sale order line
        when settling ``pos_order``. Extension hook."""
        self.ensure_one()
        return bool(
            self.qty > 0
            and not self.refunded_orderline_id
            and (
                self.order_id == pos_order
                or self.order_id.state in PAID_POS_ORDER_STATES
            )
        )

    def _sale_settle_get_sale_line(self):
        """Sale order line this line settles: the proposed one, otherwise the
        native link of pos_sale."""
        self.ensure_one()
        return self.sale_settle_line_id or self.sale_order_line_id
