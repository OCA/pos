# Copyright 2026 BINHEX Systems Solutions S.L. (https://www.binhex.es)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, api, fields, models
from odoo.exceptions import AccessError
from odoo.tools import float_compare

SETTLE_COORDINATION_FIELDS = {"pos_settle_count"}


class SaleOrder(models.Model):
    _inherit = "sale.order"

    pos_settle_count = fields.Integer(
        string="Point of Sale Settlement Counter",
        readonly=True,
        copy=False,
        help="Technical: written at the start of every settlement to serialise "
        "concurrent settlements of the same sale order.",
    )
    pos_settle_order_ids = fields.One2many(
        comodel_name="pos.order",
        inverse_name="sale_settle_sale_order_id",
        string="Point of Sale Settlements",
        readonly=True,
        groups="point_of_sale.group_pos_user",
    )

    @api.model_create_multi
    def create(self, vals_list):
        if not self.env.su:
            for vals in vals_list:
                self._pos_settle_check_coordination_fields(vals)
        return super().create(vals_list)

    def write(self, vals):
        if not self.env.su:
            self._pos_settle_check_coordination_fields(vals)
        return super().write(vals)

    @api.model
    def _pos_settle_check_coordination_fields(self, vals):
        if SETTLE_COORDINATION_FIELDS & set(vals):
            raise AccessError(
                _("The settlement counter can only be written by the server.")
            )

    def _pos_settle_coordinate(self):
        """Write on the sale order row before anything else (DA-05).

        The UPDATE locks the row and creates a new version of it: a concurrent
        settlement of the same sale order fails with a serialization error
        under REPEATABLE READ and Odoo retries the whole request, with a fresh
        snapshot. Must be called with superuser rights by the service only.
        """
        self.ensure_one()
        self.pos_settle_count += 1
        self.flush_recordset(["pos_settle_count"])

    def _pos_settle_get_syncable_lines(self):
        """Sale order lines whose quantity follows the Point of Sale: goods,
        without notes, sections or down payments. Extension hook, e.g. for
        loyalty rewards in a bridge module."""
        self.ensure_one()
        return self.order_line.filtered(
            lambda line: not line.display_type
            and not line.is_downpayment
            and line.product_id.type in ("product", "consu")
        )

    def _pos_settle_get_down_payment_lines(self):
        self.ensure_one()
        return self.order_line.filtered("is_downpayment")

    def _pos_settle_get_down_payment_balance(self, exclude_pos_order):
        """Down payment amount still available in the PoS for the whole order.

        Computed on all the down payment lines because pos_sale links the
        deduction of a settlement to a new down payment line
        (pos.order._create_order_picking), not to the original one.
        """
        self.ensure_one()
        return sum(
            line._pos_settle_get_down_payment_balance(exclude_pos_order)
            for line in self._pos_settle_get_down_payment_lines()
        )

    def _pos_settle_is_definitively_settled(self, exclude_pos_order):
        """Single source of truth: another definitive settlement order in state
        "done" for this sale order. Neither invoice_status nor amount_unpaid;
        resolved incidents do not count as settlements."""
        self.ensure_one()
        return bool(
            self.sudo().pos_settle_order_ids.filtered(
                lambda order: order != exclude_pos_order
                and order.sale_settle_mode == "definitive"
                and order.sale_settle_state == "done"
            )
        )

    def _pos_settle_compute_quantities(self, pos_order):
        """Pure computation of the new quantities (RN-08).

        :return: list of (sale order line, old quantity, new quantity)
        """
        self.ensure_one()
        definitive = pos_order.sale_settle_mode == "definitive"
        cancelled = pos_order.sale_settle_confirmation_ids.filtered(
            lambda confirmation: confirmation.kind == "cancel"
        ).sale_line_id
        lines = self._pos_settle_get_syncable_lines()
        if definitive:
            # Lines neither charged nor confirmed as cancelled are rejected by
            # the coverage validation; never reduced here.
            lines = lines.filtered(
                lambda line: line in cancelled
                or line._pos_settle_get_charged_pos_lines(pos_order)
            )
        changes = []
        for line in lines:
            charged = line._pos_settle_get_charged_qty(pos_order)
            # A partial pickup never reduces what is still pending.
            new_qty = charged if definitive else max(line.product_uom_qty, charged)
            if float_compare(
                new_qty,
                line.product_uom_qty,
                precision_rounding=line.product_uom.rounding,
            ):
                changes.append((line, line.product_uom_qty, new_qty))
        return changes

    def _pos_settle_check_amounts(self, pos_order):
        """Compare homogeneous amounts per sale order line (RN-17).

        :return: (list of errors, total accepted difference)
        """
        self.ensure_one()
        currency = self.currency_id
        per_line = self.company_id.tax_calculation_rounding_method != "round_globally"
        errors = []
        total_difference = 0.0
        for line in self._pos_settle_get_syncable_lines():
            pos_lines = line._pos_settle_get_charged_pos_lines(pos_order).filtered(
                lambda pos_line: pos_line.order_id == pos_order
            )
            if not pos_lines:
                continue
            charged = sum(pos_lines.mapped("price_subtotal_incl"))
            quantity = line._pos_settle_get_charged_qty(pos_order, scope="ticket")
            price = line.price_unit * (1 - (line.discount or 0.0) / 100.0)
            expected = line.tax_id.compute_all(
                price,
                currency=currency,
                quantity=quantity,
                product=line.product_id,
                partner=self.partner_shipping_id,
            )["total_included"]
            difference = currency.round(charged - expected)
            tolerance = currency.rounding * (len(pos_lines) if per_line else 1)
            if (
                float_compare(
                    abs(difference), tolerance, precision_rounding=currency.rounding
                )
                > 0
            ):
                errors.append(
                    _(
                        "%(product)s: charged %(charged)s, expected %(expected)s.",
                        product=line.product_id.display_name,
                        charged=currency.round(charged),
                        expected=currency.round(expected),
                    )
                )
            else:
                total_difference += difference
        return errors, total_difference
