# Copyright 2026 BINHEX Systems Solutions S.L. (https://www.binhex.es)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import logging

from markupsafe import Markup, escape

from odoo import Command, _, api, fields, models
from odoo.exceptions import AccessError, UserError
from odoo.tools import float_compare, float_is_zero, float_round

_logger = logging.getLogger(__name__)

# Written only by the server (RN-18).
SETTLE_CONTROL_FIELDS = {
    "sale_settle_state",
    "sale_settle_incident_type",
    "sale_settle_message",
    "sale_settle_resolved_uid",
    "sale_settle_resolved_date",
}
# Input data of the Point of Sale: only while the order is a draft.
SETTLE_INPUT_FIELDS = {
    "sale_settle_sale_order_id",
    "sale_settle_mode",
    "sale_settle_decision",
    "sale_settle_confirmation_ids",
}
CONFIRMATION_KINDS = ("cancel", "excess", "price")


class SaleSettleIntegrityError(UserError):
    """Identity condition failing once the sale order is coordinated."""


class PosOrder(models.Model):
    _inherit = "pos.order"

    sale_settle_sale_order_id = fields.Many2one(
        comodel_name="sale.order",
        string="Settled Sale Order",
        readonly=True,
        copy=False,
        index="btree_not_null",
        ondelete="restrict",
    )
    sale_settle_mode = fields.Selection(
        selection=[("definitive", "Definitive"), ("partial", "Partial pickup")],
        string="Settlement Mode",
        readonly=True,
        copy=False,
    )
    sale_settle_decision = fields.Selection(
        selection=[
            ("update", "Update the sale order"),
            ("cancel", "Sell in the Point of Sale and cancel the sale order"),
        ],
        string="Settlement Decision",
        readonly=True,
        copy=False,
    )
    sale_settle_confirmation_ids = fields.One2many(
        comodel_name="pos.order.sale.settle.confirmation",
        inverse_name="pos_order_id",
        string="Settlement Confirmations",
        readonly=True,
        copy=False,
    )
    sale_settle_state = fields.Selection(
        selection=[
            ("none", "Not processed"),
            ("done", "Applied"),
            ("incident", "Incident"),
            ("resolved", "Resolved"),
        ],
        string="Settlement State",
        default="none",
        required=True,
        readonly=True,
        copy=False,
        index=True,
    )
    sale_settle_incident_type = fields.Selection(
        selection=[("integrity", "Integrity"), ("commercial", "Commercial")],
        string="Incident Type",
        readonly=True,
        copy=False,
    )
    sale_settle_message = fields.Text(
        string="Settlement Details",
        readonly=True,
        copy=False,
    )
    sale_settle_resolved_uid = fields.Many2one(
        comodel_name="res.users",
        string="Resolved By",
        readonly=True,
        copy=False,
    )
    sale_settle_resolved_date = fields.Datetime(
        string="Resolved On",
        readonly=True,
        copy=False,
    )

    # ------------------------------------------------------------------
    # Protection of the settlement fields (RN-18, DA-08)
    # ------------------------------------------------------------------

    @api.model_create_multi
    def create(self, vals_list):
        if not self.env.su:
            for vals in vals_list:
                if SETTLE_CONTROL_FIELDS & set(vals):
                    raise AccessError(
                        _("The settlement state can only be set by the server.")
                    )
        return super().create(vals_list)

    def write(self, vals):
        if not self.env.su:
            if SETTLE_CONTROL_FIELDS & set(vals):
                raise AccessError(
                    _("The settlement state can only be set by the server.")
                )
            if SETTLE_INPUT_FIELDS & set(vals) and any(
                order.state != "draft" for order in self
            ):
                raise AccessError(
                    _("The settlement data of a paid order cannot be modified.")
                )
        return super().write(vals)

    # ------------------------------------------------------------------
    # Import from the Point of Sale
    # ------------------------------------------------------------------

    @api.model
    def _order_fields(self, ui_order):
        vals = super()._order_fields(ui_order)
        vals.update(self._sale_settle_order_fields(ui_order))
        return vals

    @api.model
    def _sale_settle_order_fields(self, ui_order):
        """Input data of the settlement, never trusted (RN-16, RN-18).

        Ignored when the feature is disabled; identifiers are kept only if
        the records exist, and the rest is validated when settling.
        """
        settle = ui_order.get("sale_settle")
        session = self.env["pos.session"].browse(ui_order.get("pos_session_id"))
        if (
            not isinstance(settle, dict)
            or not session.config_id.sale_settle_update_order
        ):
            return {}
        sale_order = self.env["sale.order"]
        if isinstance(settle.get("order_id"), int):
            sale_order = sale_order.sudo().browse(settle["order_id"]).exists()
        if not sale_order:
            return {}
        mode = settle.get("mode")
        decision = settle.get("decision")
        commands = [Command.clear()]
        for item in settle.get("confirmations") or []:
            values = self._sale_settle_prepare_confirmation(sale_order, item)
            if values:
                commands.append(Command.create(values))
        return {
            "sale_settle_sale_order_id": sale_order.id,
            "sale_settle_mode": mode if mode in ("definitive", "partial") else False,
            "sale_settle_decision": decision if decision == "cancel" else "update",
            "sale_settle_confirmation_ids": commands,
        }

    @api.model
    def _sale_settle_prepare_confirmation(self, sale_order, item):
        if not isinstance(item, dict) or item.get("kind") not in CONFIRMATION_KINDS:
            return {}
        line_id = item.get("sale_line_id")
        if not isinstance(line_id, int) or line_id not in sale_order.order_line.ids:
            return {}
        try:
            return {
                "sale_line_id": line_id,
                "kind": item["kind"],
                "ordered_qty": float(item.get("ordered_qty") or 0.0),
                "charged_before_qty": float(item.get("charged_before_qty") or 0.0),
                "charged_ticket_qty": float(item.get("charged_ticket_qty") or 0.0),
                "price_unit": float(item.get("price_unit") or 0.0),
            }
        except (TypeError, ValueError):
            return {}

    # ------------------------------------------------------------------
    # Settlement service
    # ------------------------------------------------------------------

    def _create_order_picking(self):
        # Before pos_sale, which confirms the sale orders and adjusts their
        # pickings from sale_order_line_id (DA-03). super() is standard code:
        # its errors behave exactly as without this module (DA-06).
        for order in self:
            if order.sale_settle_sale_order_id and order.sale_settle_state == "none":
                order._sale_settle_process()
        return super()._create_order_picking()

    def _sale_settle_process(self):
        self.ensure_one()
        if not self.config_id.sale_settle_update_order:
            return  # disabled before the synchronisation: standard flow
        error = self._sale_settle_check_identity()
        if error:
            self._sale_settle_handle_integrity(error)
            return
        sale_order = self.sale_settle_sale_order_id.sudo()
        try:
            with self.env.cr.savepoint():
                sale_order._pos_settle_coordinate()
                # Identity again, with the sale order coordinated (RN-20).
                error = self._sale_settle_check_identity()
                if error:
                    raise SaleSettleIntegrityError(error)
                if self.sale_settle_decision == "cancel":
                    self._sale_settle_cancel_sale_order(sale_order)
                    return
                errors = self._sale_settle_validate_before_links(sale_order)
                self._sale_settle_materialize_links(sale_order)
                # Coverage and confirmations, on the structure of the sale
                # order shown in the Point of Sale.
                errors += self._sale_settle_validate_after_links(sale_order)
                if errors:
                    raise UserError("\n".join(errors))
                price_items, adjusted = self._sale_settle_apply_prices(sale_order)
                amount_errors, difference = sale_order._pos_settle_check_amounts(self)
                if amount_errors:
                    raise UserError("\n".join(amount_errors))
                changes = self._sale_settle_apply_quantities(sale_order, adjusted)
                self._sale_settle_set_done(
                    sale_order, changes, difference, extra_items=price_items
                )
        except SaleSettleIntegrityError as error:
            self._sale_settle_handle_integrity(error.args[0])
        except UserError as error:  # AccessError, ValidationError included
            self._sale_settle_set_incident(
                "commercial", error.args[0], sale_order=sale_order
            )

    def _sale_settle_check_identity(self):
        """Identity checks, with the rights of the user and no writes (RN-09 a).

        :return: error message, or False
        """
        self.ensure_one()
        try:
            sale_order = self.sale_settle_sale_order_id.exists()
            if not sale_order:
                return _("The sale order being settled does not exist anymore.")
            # Explicit: the cache is shared with sudo(), so reading a field
            # does not always check the access of the user.
            sale_order.check_access_rights("read")
            sale_order.check_access_rule("read")
            if sale_order.company_id != self.company_id:
                return _("The sale order belongs to another company.")
            if (
                not self.partner_id
                or sale_order.partner_id.commercial_partner_id
                != self.partner_id.commercial_partner_id
            ):
                return _("The customer of the order is not the one of the sale order.")
            if self._sale_settle_get_foreign_lines(sale_order):
                return _("The order is linked to lines of other sale orders.")
            if self.sale_settle_confirmation_ids.sale_line_id.order_id - sale_order:
                return _("A confirmation refers to another sale order.")
        except AccessError:
            return _("You are not allowed to read the sale order being settled.")
        return False

    def _sale_settle_get_foreign_lines(self, sale_order):
        """Lines of this order linked (proposed or natively) elsewhere."""
        self.ensure_one()
        return self.lines.filtered(
            lambda line: (
                line.sale_settle_line_id
                and line.sale_settle_line_id.order_id != sale_order
            )
            or (
                line.sale_order_line_id
                and line.sale_order_line_id.order_id != sale_order
            )
            or (line.sale_order_origin_id and line.sale_order_origin_id != sale_order)
        )

    def _sale_settle_handle_integrity(self, message):
        """Integrity incident: incompatible native links are detached before
        pos_sale processes them (DA-13); compatible ones are kept."""
        self.ensure_one()
        order = self.sudo()
        sale_order = order.sale_settle_sale_order_id
        compatible = (
            sale_order
            and sale_order.company_id == order.company_id
            and order.partner_id
            and sale_order.partner_id.commercial_partner_id
            == order.partner_id.commercial_partner_id
        )
        target = sale_order if compatible else self.env["sale.order"]
        lines = order._sale_settle_get_foreign_lines(target) if target else order.lines
        lines = lines.filtered(
            lambda line: line.sale_order_line_id
            or line.sale_order_origin_id
            or line.sale_settle_line_id
        )
        if lines:
            lines.write(
                {
                    "sale_order_line_id": False,
                    "sale_order_origin_id": False,
                    "sale_settle_line_id": False,
                }
            )
        self._sale_settle_set_incident("integrity", message)

    def _sale_settle_validate_before_links(self, sale_order):
        """Commercial checks of the sale order and of every participating line
        of goods, proposed or native (RN-09 b, RN-12)."""
        self.ensure_one()
        errors = []
        if sale_order.state not in ("draft", "sent", "sale"):
            errors.append(_("The sale order is locked or cancelled."))
        if sale_order.invoice_ids.filtered(lambda move: move.state != "cancel"):
            errors.append(_("The sale order has invoices."))
        if sale_order.picking_ids.filtered(lambda picking: picking.state == "done"):
            errors.append(_("The sale order has validated transfers."))
        if sale_order._pos_settle_is_definitively_settled(self):
            errors.append(_("The sale order has already been settled."))
        mode = self.sale_settle_mode
        if mode not in ("definitive", "partial") or (
            mode == "partial" and not self.config_id.sale_settle_allow_partial
        ):
            errors.append(_("This settlement mode is not allowed."))
        if self.pricelist_id.currency_id != sale_order.currency_id:
            errors.append(
                _("The currency of the order is not the one of the sale order.")
            )
        errors += self._sale_settle_check_lines(sale_order)
        errors += self._sale_settle_check_down_payments(sale_order)
        return errors

    @api.model
    def _sale_settle_get_agreed_terms(self, sale_line):
        """Price and discount of a sale order line, with the price in the unit
        of the product, as pos_sale loads it (read_converted)."""
        price = sale_line.product_uom._compute_price(
            sale_line.price_unit, sale_line.product_id.uom_id
        )
        return price, sale_line.discount or 0.0

    @api.model
    def _sale_settle_get_terms_key(self, price, discount):
        price_digits = self.env["decimal.precision"].precision_get("Product Price")
        return (
            float_round(price, precision_digits=price_digits),
            float_round(discount or 0.0, precision_digits=2),
        )

    def _sale_settle_get_participating_lines(self, sale_order):
        """Lines of goods of this order charged for the sale order."""
        self.ensure_one()
        syncable = sale_order._pos_settle_get_syncable_lines()
        return self.lines.sudo().filtered(
            lambda line: line._sale_settle_get_sale_line() in syncable
            and line.qty > 0
            and not line.refunded_orderline_id
        )

    def _sale_settle_check_lines(self, sale_order):
        """Product and taxes always match the sale order line (RN-09 b). The
        price and the discount too, unless the cashier can choose what to do
        with the differences: then a price above the agreed one needs the
        acceptance of the customer."""
        self.ensure_one()
        errors = []
        price_digits = self.env["decimal.precision"].precision_get("Product Price")
        ask = self.config_id.sale_settle_ask_differences
        increased = {}
        for line in self._sale_settle_get_participating_lines(sale_order):
            sale_line = line._sale_settle_get_sale_line()
            price, discount = self._sale_settle_get_agreed_terms(sale_line)
            same_terms = self._sale_settle_get_terms_key(
                line.price_unit, line.discount
            ) == self._sale_settle_get_terms_key(price, discount)
            if (
                line.product_id != sale_line.product_id
                or line.tax_ids_after_fiscal_position != sale_line.tax_id
                or (not ask and not same_terms)
            ):
                errors.append(
                    _(
                        "%(product)s: product, price, discount or taxes differ "
                        "from the sale order line.",
                        product=line.full_product_name or line.product_id.display_name,
                    )
                )
                continue
            charged = line.price_unit * (1 - (line.discount or 0.0) / 100.0)
            agreed = price * (1 - discount / 100.0)
            if float_compare(charged, agreed, precision_digits=price_digits) > 0:
                increased[sale_line] = max(increased.get(sale_line, 0.0), charged)
        accepted = {
            confirmation.sale_line_id: confirmation.price_unit
            for confirmation in self.sale_settle_confirmation_ids.sudo()
            if confirmation.kind == "price"
        }
        for sale_line in set(increased) | set(accepted):
            if sale_line not in increased or float_compare(
                accepted.get(sale_line, 0.0),
                increased[sale_line],
                precision_digits=price_digits,
            ):
                errors.append(
                    _(
                        "%(product)s: the price above the ordered one was not "
                        "accepted by the customer.",
                        product=sale_line.product_id.display_name,
                    )
                )
        return errors

    def _sale_settle_check_down_payments(self, sale_order):
        """Deduction of the down payments, at sale order level (RN-12)."""
        self.ensure_one()
        product = self.config_id.down_payment_product_id
        deductions = self.lines.filtered(
            lambda line: product
            and line.product_id == product
            and line.qty < 0
            and line.sale_order_origin_id == sale_order
        )
        currency = sale_order.currency_id
        if self.sale_settle_mode == "partial" and self.sale_settle_decision != "cancel":
            if deductions:
                return [_("A partial pickup cannot deduct down payments.")]
            return []
        balance = max(sale_order._pos_settle_get_down_payment_balance(self), 0.0)
        deducted = -sum(deductions.mapped("price_subtotal_incl"))
        if currency.compare_amounts(deducted, balance):
            return [
                _(
                    "The down payment deduction (%(deducted)s) does not match "
                    "the available down payment (%(balance)s).",
                    deducted=currency.round(deducted),
                    balance=currency.round(balance),
                )
            ]
        return []

    def _sale_settle_materialize_links(self, sale_order):
        """Copy the validated proposals to the standard links (DA-04)."""
        self.ensure_one()
        lines = self.lines.filtered("sale_settle_line_id").sudo()
        for line in lines:
            line.write(
                {
                    "sale_order_line_id": line.sale_settle_line_id.id,
                    "sale_order_origin_id": sale_order.id,
                }
            )

    def _sale_settle_validate_after_links(self, sale_order):
        """Coverage and confirmations, once every link is effective
        (RN-07, RN-08)."""
        self.ensure_one()
        errors = []
        syncable = sale_order._pos_settle_get_syncable_lines()
        confirmations = self.sale_settle_confirmation_ids.sudo()
        if self.sale_settle_mode == "definitive":
            unlinked = self.lines.filtered(
                lambda line: line.product_id in syncable.product_id
                and not line.sale_order_line_id
                and line.qty > 0
                and not line.refunded_orderline_id
            )
            if unlinked:
                errors.append(
                    _(
                        "Products of the sale order without link: %s.",
                        ", ".join(
                            line.full_product_name or line.product_id.display_name
                            for line in unlinked
                        ),
                    )
                )
            cancelled = confirmations.filtered(
                lambda c: c.kind == "cancel"
            ).sale_line_id
            for line in syncable:
                if (
                    not line._pos_settle_get_charged_pos_lines(self)
                    and line not in cancelled
                ):
                    errors.append(
                        _(
                            "%(product)s: not charged and its cancellation was "
                            "not confirmed.",
                            product=line.product_id.display_name,
                        )
                    )
        else:
            excess = confirmations.filtered(lambda c: c.kind == "excess").sale_line_id
            for line in syncable:
                uom = line.product_id.uom_id
                ordered = line.product_uom._compute_quantity(
                    line.product_uom_qty, uom, round=False
                )
                charged = line._pos_settle_get_charged_qty(self, uom=uom)
                if (
                    float_compare(charged, ordered, precision_rounding=uom.rounding) > 0
                    and line not in excess
                ):
                    errors.append(
                        _(
                            "%(product)s: the quantity above the ordered one was "
                            "not confirmed.",
                            product=line.product_id.display_name,
                        )
                    )
        errors += self._sale_settle_check_confirmations(confirmations)
        return errors

    def _sale_settle_check_confirmations(self, confirmations):
        """Confirmations must match the current values (RN-07, RN-08)."""
        self.ensure_one()
        errors = []
        for confirmation in confirmations:
            line = confirmation.sale_line_id
            uom = line.product_id.uom_id
            ordered = line.product_uom._compute_quantity(
                line.product_uom_qty, uom, round=False
            )
            before = line._pos_settle_get_charged_qty(self, scope="before", uom=uom)
            ticket = line._pos_settle_get_charged_qty(self, scope="ticket", uom=uom)
            outdated = any(
                float_compare(expected, given, precision_rounding=uom.rounding)
                for expected, given in (
                    (ordered, confirmation.ordered_qty),
                    (before, confirmation.charged_before_qty),
                    (ticket, confirmation.charged_ticket_qty),
                )
            )
            wrong_kind = (
                confirmation.kind == "cancel"
                and (
                    self.sale_settle_mode != "definitive"
                    or float_compare(
                        before + ticket, 0, precision_rounding=uom.rounding
                    )
                    > 0
                )
            ) or (
                confirmation.kind == "excess"
                and (
                    self.sale_settle_mode != "partial"
                    or float_compare(
                        before + ticket, ordered, precision_rounding=uom.rounding
                    )
                    <= 0
                )
            )
            wrong_kind = wrong_kind or (
                confirmation.kind == "price"
                and not self.config_id.sale_settle_ask_differences
            )
            if outdated or wrong_kind:
                errors.append(
                    _(
                        "%(product)s: the confirmation does not match the "
                        "current quantities.",
                        product=line.product_id.display_name,
                    )
                )
        return errors

    def _sale_settle_apply_prices(self, sale_order):
        """Prices and discounts charged that differ from the sale order, when
        the cashier chose to update it.

        For every sale order line, its lines in this order are grouped by
        price and discount. The group with the agreed terms, otherwise the one
        with the largest quantity, settles the sale order line; the other
        groups stay as standard Point of Sale lines. When the settling group
        has other terms, the sale order line takes them, unless part of it
        is still pending or was already charged at the agreed terms: then a
        new sale order line is created for what is charged now.

        :return: (messages for the sale order, sale order lines whose moves
            must be adjusted)
        """
        self.ensure_one()
        items = []
        adjusted = self.env["sale.order.line"]
        if not self.config_id.sale_settle_ask_differences:
            return items, adjusted
        partial = self.sale_settle_mode == "partial"
        unlink_values = {
            "sale_settle_line_id": False,
            "sale_order_line_id": False,
            "sale_order_origin_id": False,
        }
        for sale_line in sale_order._pos_settle_get_syncable_lines():
            pos_lines = (
                sale_line._pos_settle_get_charged_pos_lines(self)
                .filtered(lambda pos_line: pos_line.order_id == self)
                .sorted("id")
            )
            if not pos_lines:
                continue
            agreed_key = self._sale_settle_get_terms_key(
                *self._sale_settle_get_agreed_terms(sale_line)
            )
            groups = {}
            for pos_line in pos_lines:
                key = self._sale_settle_get_terms_key(
                    pos_line.price_unit, pos_line.discount
                )
                groups[key] = groups.get(key, pos_line.browse()) | pos_line
            if list(groups) == [agreed_key]:
                continue
            main_key = (
                agreed_key
                if agreed_key in groups
                else max(groups, key=lambda key: sum(groups[key].mapped("qty")))
            )
            main = groups[main_key]
            uom_name = sale_line.product_id.uom_id.name
            others = pos_lines - main
            if others:
                others.write(unlink_values)
                items.append(
                    _(
                        "%(product)s: %(qty)s %(uom)s charged with other price or "
                        "discount stay as Point of Sale sales.",
                        product=sale_line.product_id.display_name,
                        qty=sum(others.mapped("qty")),
                        uom=uom_name,
                    )
                )
            if main_key == agreed_key:
                continue
            new_price, new_discount = main[0].price_unit, main[0].discount
            price = sale_line.product_id.uom_id._compute_price(
                new_price, sale_line.product_uom
            )
            uom = sale_line.product_uom
            before = sale_line._pos_settle_get_charged_qty(self, scope="before")
            if partial or float_compare(before, 0, precision_rounding=uom.rounding) > 0:
                # Keep the agreed terms for what is pending or already charged.
                qty = sale_line._pos_settle_get_charged_qty(self, scope="ticket")
                new_line = sale_line._pos_settle_split(qty, price, new_discount)
                main.write({"sale_settle_line_id": new_line.id})
                main.filtered("sale_order_line_id").write(
                    {"sale_order_line_id": new_line.id}
                )
                if partial:
                    sale_line._pos_settle_write_quantity(
                        max(sale_line.product_uom_qty - qty, before)
                    )
                adjusted |= sale_line
                items.append(
                    _(
                        "%(product)s: new line of %(qty)s %(uom)s at %(price)s "
                        "with %(discount)s%% discount.",
                        product=sale_line.product_id.display_name,
                        qty=qty,
                        uom=uom.name,
                        price=price,
                        discount=new_discount,
                    )
                )
            else:
                items.append(
                    _(
                        "%(product)s: price %(old_price)s → %(price)s, discount "
                        "%(old_discount)s%% → %(discount)s%%.",
                        product=sale_line.product_id.display_name,
                        old_price=sale_line.price_unit,
                        price=price,
                        old_discount=sale_line.discount,
                        discount=new_discount,
                    )
                )
                sale_line.with_context(skip_procurement=True).write(
                    {"price_unit": price, "discount": new_discount}
                )
        return items, adjusted

    def _sale_settle_cancel_sale_order(self, sale_order):
        """Everything is sold in the Point of Sale and the sale order is
        cancelled. The down payment deduction stays in this order, without
        link, so that the customer does not lose the down payment."""
        self.ensure_one()
        errors = []
        if (
            not self.config_id.sale_settle_ask_differences
            or not self.env.user.has_group(
                "pos_sale_order_update.pos_order_group_sale_settle_cancel"
            )
        ):
            errors.append(_("You are not allowed to cancel the sale order."))
        if sale_order.state not in ("draft", "sent", "sale"):
            errors.append(_("The sale order is locked or cancelled."))
        if sale_order.invoice_ids.filtered(lambda move: move.state != "cancel"):
            errors.append(_("The sale order has invoices."))
        if sale_order.picking_ids.filtered(lambda picking: picking.state == "done"):
            errors.append(_("The sale order has validated transfers."))
        if any(
            line._pos_settle_get_charged_pos_lines(self).filtered(
                lambda pos_line: pos_line.order_id != self
            )
            for line in sale_order._pos_settle_get_syncable_lines()
        ):
            errors.append(_("The sale order was already partially picked up."))
        errors += self._sale_settle_check_down_payments(sale_order)
        if errors:
            raise UserError("\n".join(errors))
        product = self.config_id.down_payment_product_id
        deductions = self.lines.filtered(
            lambda line: product and line.product_id == product and line.qty < 0
        )
        self.lines.sudo().filtered(
            lambda line: line.sale_settle_line_id
            or line.sale_order_line_id
            or line.sale_order_origin_id
        ).write(
            {
                "sale_settle_line_id": False,
                "sale_order_line_id": False,
                "sale_order_origin_id": False,
            }
        )
        sale_order._action_cancel()
        items = [
            _("The sale order was cancelled: everything was sold in %s.", self.name)
        ]
        if deductions:
            items.append(
                _(
                    "Down payment applied in %(order)s: %(amount)s.",
                    order=self.name,
                    amount=sale_order.currency_id.round(
                        -sum(deductions.mapped("price_subtotal_incl"))
                    ),
                )
            )
        self._sale_settle_set_done(sale_order, [], 0.0, extra_items=items)

    def _sale_settle_apply_quantities(self, sale_order, adjusted=None):
        """:param adjusted: sale order lines changed without any line of this
        order linked to them, whose moves are adjusted here."""
        self.ensure_one()
        changes = sale_order._pos_settle_compute_quantities(self)
        for sale_line, _old_qty, new_qty in changes:
            sale_line._pos_settle_write_quantity(new_qty)
        adjusted = adjusted or self.env["sale.order.line"]
        if self.sale_settle_mode == "definitive":
            adjusted |= self.sale_settle_confirmation_ids.filtered(
                lambda confirmation: confirmation.kind == "cancel"
            ).sale_line_id
        self._sale_settle_adjust_unlinked_moves(sale_order.order_line & adjusted)
        return changes

    def _sale_settle_adjust_unlinked_moves(self, sale_lines):
        """Adjust the pending moves of sale order lines changed without any
        line of this order linked to them: remainders cancelled by a
        definitive settlement (RN-08) and lines split by a price change.

        pos_sale only adjusts the moves of the sale order lines linked to the
        ticket, so the same adjustment is applied here, before pos_sale, which
        cancels the pickings whose moves are all at zero.
        """
        self.ensure_one()
        pickings = self.env["stock.picking"]
        for sale_line in sale_lines:
            group_moves = sale_line.move_ids.group_id.stock_move_ids
            pending_moves = sale_line.move_ids.filtered(
                lambda m: m.picking_id.state in ("waiting", "confirmed", "assigned")
            )
            for move in pending_moves:
                new_qty = max(sale_line.product_uom_qty - sale_line.qty_delivered, 0)
                move.product_uom_qty = sale_line.compute_uom_qty(new_qty, move, False)
                # Multi-step deliveries, as pos_sale does.
                for other in group_moves.filtered(
                    lambda m, move=move: m.state in ("waiting", "confirmed", "assigned")
                    and m.product_id == move.product_id
                ):
                    other.product_uom_qty = move.product_uom_qty
                    pickings |= other.picking_id
                pickings |= move.picking_id
        for picking in pickings:
            if all(
                float_is_zero(
                    move.product_uom_qty, precision_rounding=move.product_uom.rounding
                )
                for move in picking.move_ids
            ):
                picking.action_cancel()

    # ------------------------------------------------------------------
    # State and traceability (RN-14, RN-15)
    # ------------------------------------------------------------------

    def _sale_settle_get_header(self):
        self.ensure_one()
        return _(
            "Point of Sale settlement %(order)s (%(mode)s), session %(session)s, "
            "point of sale %(config)s, user %(user)s.",
            order=self.name,
            mode=dict(self._fields["sale_settle_mode"].selection).get(
                self.sale_settle_mode, ""
            ),
            session=self.session_id.name,
            config=self.config_id.name,
            user=self.env.user.name,
        )

    def _sale_settle_set_done(self, sale_order, changes, difference, extra_items=None):
        self.ensure_one()
        items = list(extra_items or []) + [
            _(
                "%(product)s: %(old)s → %(new)s %(uom)s",
                product=line.product_id.display_name,
                old=old_qty,
                new=new_qty,
                uom=line.product_uom.name,
            )
            for line, old_qty, new_qty in changes
        ]
        if not sale_order.currency_id.is_zero(difference):
            items.append(
                _(
                    "Accepted rounding difference: %s",
                    sale_order.currency_id.round(difference),
                )
            )
        header = self._sale_settle_get_header()
        self.sudo().write(
            {
                "sale_settle_state": "done",
                "sale_settle_incident_type": False,
                "sale_settle_message": "\n".join([header] + items),
            }
        )
        body = Markup("<p>%s</p>") % header
        if items:
            body += Markup("<ul>%s</ul>") % Markup("").join(
                Markup("<li>%s</li>") % escape(item) for item in items
            )
        sale_order.message_post(body=body)

    def _sale_settle_set_incident(self, kind, message, sale_order=None):
        self.ensure_one()
        header = self._sale_settle_get_header()
        self.sudo().write(
            {
                "sale_settle_state": "incident",
                "sale_settle_incident_type": kind,
                "sale_settle_message": "\n".join([header, message]),
            }
        )
        _logger.info(
            "Settlement of %s by PoS order %s not applied (%s): %s",
            self.sale_settle_sale_order_id.sudo().name,
            self.name,
            kind,
            message,
        )
        # Only commercial incidents passed the identity checks: never post on
        # a sale order the order is not entitled to (RN-14).
        if kind == "commercial" and sale_order:
            body = Markup("<p>%s</p><p>%s</p>") % (
                header,
                _("The sale order was not updated: %s", message),
            )
            sale_order.message_post(body=body)

    def action_sale_settle_mark_resolved(self):
        if not self.env.user.has_group("point_of_sale.group_pos_manager"):
            raise AccessError(
                _("Only Point of Sale administrators can resolve settlements.")
            )
        if any(order.sale_settle_state != "incident" for order in self):
            raise UserError(_("Only settlement incidents can be resolved."))
        self.sudo().write(
            {
                "sale_settle_state": "resolved",
                "sale_settle_resolved_uid": self.env.uid,
                "sale_settle_resolved_date": fields.Datetime.now(),
            }
        )
        return True
