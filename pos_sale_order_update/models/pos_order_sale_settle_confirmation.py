# Copyright 2026 BINHEX Systems Solutions S.L. (https://www.binhex.es)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, api, fields, models
from odoo.exceptions import AccessError


class PosOrderSaleSettleConfirmation(models.Model):
    """Confirmation given by the cashier on a sale order line while settling
    it: cancellation of the remaining quantity in a definitive settlement, a
    quantity above the ordered one in a partial pickup, or a price above the
    agreed one accepted by the customer.

    The quantities are those shown in the Point of Sale when confirming, in
    the unit of measure of the product, so that the server can check that the
    confirmation still matches the current values.
    """

    _name = "pos.order.sale.settle.confirmation"
    _description = "Point of Sale Sale Order Settlement Confirmation"

    pos_order_id = fields.Many2one(
        comodel_name="pos.order",
        required=True,
        index=True,
        ondelete="cascade",
    )
    company_id = fields.Many2one(
        related="pos_order_id.company_id",
        store=True,
        index=True,
    )
    sale_line_id = fields.Many2one(
        comodel_name="sale.order.line",
        string="Sale Order Line",
        required=True,
        ondelete="restrict",
    )
    kind = fields.Selection(
        selection=[
            ("cancel", "Cancel remaining quantity"),
            ("excess", "Quantity above the ordered one"),
            ("price", "Price above the ordered one accepted by the customer"),
        ],
        required=True,
    )
    price_unit = fields.Float(
        string="Accepted Price",
        # Unrounded, as charged: compared with the precision of the prices.
        digits=(16, 6),
        help="Highest unit price charged for the line, discount included, in "
        "the unit of measure of the product, accepted by the customer.",
    )
    ordered_qty = fields.Float(
        string="Ordered Quantity",
        digits="Product Unit of Measure",
        required=True,
    )
    charged_before_qty = fields.Float(
        string="Charged Before",
        digits="Product Unit of Measure",
        required=True,
    )
    charged_ticket_qty = fields.Float(
        string="Charged In This Order",
        digits="Product Unit of Measure",
        required=True,
    )

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        if not self.env.su:
            records._check_settlement_draft()
        return records

    def _check_settlement_draft(self):
        """Confirmations only belong to draft settlement orders, and point to
        lines of the sale order being settled (record rules enforce the same
        on creation and deletion; this check also covers the sale line)."""
        for record in self:
            order = record.pos_order_id
            if (
                order.state != "draft"
                or not order.sale_settle_sale_order_id
                or record.sale_line_id.order_id != order.sale_settle_sale_order_id
            ):
                raise AccessError(
                    _(
                        "Settlement confirmations can only be created with a "
                        "draft settlement order and for lines of its sale order."
                    )
                )
