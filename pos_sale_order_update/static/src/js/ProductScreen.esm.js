/** @odoo-module **/
/*
    Copyright 2026 BINHEX Systems Solutions S.L. (https://www.binhex.es)
    License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
*/

import {Orderline} from "point_of_sale.models";
import ProductScreen from "point_of_sale.ProductScreen";
import Registries from "point_of_sale.Registries";

const PosSaleOrderUpdateProductScreen = (OriginalProductScreen) =>
    class extends OriginalProductScreen {
        async _onClickPay() {
            if (!(await this._saleSettleCheckBeforePayment())) {
                return;
            }
            return super._onClickPay(...arguments);
        }

        /**
         * Checks before the payment (RN-07, RN-08, RN-13). Confirmations are
         * always collected again here, with the current values; the server
         * rejects any that do not match.
         *
         * @returns {Promise<Boolean>} whether the payment can go on
         */
        async _saleSettleCheckBeforePayment() {
            const order = this.env.pos.get_order();
            const config = this.env.pos.config;
            if (!order || !order.sale_settle || !config.sale_settle_update_order) {
                return true;
            }
            order._saleSettleClearConfirmations();
            if (order.sale_settle.mode === "definitive") {
                const unlinked = order.saleSettleGetUnlinkedLines();
                if (unlinked.length) {
                    await this.showPopup("ErrorPopup", {
                        title: this.env._t("Definitive settlement not possible"),
                        body: _.str.sprintf(
                            this.env._t(
                                "These products of the sale order are not linked to it: %s. Remove or correct those lines, or use a partial pickup if it is allowed."
                            ),
                            unlinked
                                .map((line) => line.get_full_product_name())
                                .join(", ")
                        ),
                    });
                    return false;
                }
            }
            if (config.sale_settle_ask_differences) {
                const decision = await this._saleSettleAskDifferences(order);
                if (!decision) {
                    return false;
                }
                if (decision === "cancel") {
                    // Everything is sold in the Point of Sale.
                    return true;
                }
            } else if (!(await this._saleSettleConfirmQuantities(order))) {
                return false;
            }
            if (order.saleSettleHasPartialDeductions()) {
                await this.showPopup("ErrorPopup", {
                    title: this.env._t("Down payment in a partial pickup"),
                    body: this.env._t(
                        "A partial pickup cannot deduct down payments. Remove the down payment deduction or make the settlement definitive."
                    ),
                });
                order._saleSettleClearConfirmations();
                return false;
            }
            if (config.sale_settle_double_charge_warning) {
                const products = order.saleSettleGetDoubleChargedProducts();
                if (products.length) {
                    const {confirmed} = await this.showPopup("ConfirmPopup", {
                        title: this.env._t("Possible double charge"),
                        body: _.str.sprintf(
                            this.env._t(
                                "The order still contains the lines loaded from the sale order and also new lines for the same products: %s. Do you want to continue?"
                            ),
                            products.join(", ")
                        ),
                        confirmText: this.env._t("Continue"),
                        cancelText: this.env._t("Back"),
                    });
                    if (!confirmed) {
                        order._saleSettleClearConfirmations();
                        return false;
                    }
                }
            }
            return true;
        }

        /**
         * Unit price as the order lines show it (taxes included or not, as
         * configured), computed by a line that is not added to the order.
         *
         * @param {Object} order - the order being paid
         * @param {Object} product - the product
         * @param {Number} price - unit price, in the unit of the product
         * @param {Number} discount - discount, in percent
         * @returns {Number} the price to display
         */
        _saleSettleDisplayPrice(order, product, price, discount) {
            if (!product) {
                return price;
            }
            const line = Orderline.create(
                {},
                {pos: this.env.pos, order, product, price}
            );
            line.set_unit_price(price);
            line.set_discount(discount || 0);
            return line.get_unit_display_price();
        }

        _saleSettleFormatCharge(qty, uom, price, discount) {
            const text = _.str.sprintf(
                this.env._t("%s %s at %s"),
                this.env.pos.formatProductQty(qty),
                uom,
                this.env.pos.format_currency(price)
            );
            return discount
                ? _.str.sprintf(this.env._t("%s, %s%% discount"), text, discount)
                : text;
        }

        /**
         * With sale_settle_ask_differences: show the differences with the
         * sale order and collect the decision of the cashier.
         *
         * @param {Object} order - the order being paid
         * @returns {Promise<String|Boolean>} "update", "cancel" or false
         */
        async _saleSettleAskDifferences(order) {
            const differences = order.saleSettleGetDifferences();
            if (!differences.length) {
                return "update";
            }
            const rows = differences.map((status) => {
                const product = this.env.pos.db.get_product_by_id(
                    status.item.product_id
                );
                const uom =
                    product && product.get_unit() ? product.get_unit().name : "";
                return {
                    id: status.item.id,
                    name: status.item.name,
                    ordered: this._saleSettleFormatCharge(
                        status.ordered_qty,
                        uom,
                        this._saleSettleDisplayPrice(
                            order,
                            product,
                            status.item.price_unit,
                            status.item.discount
                        ),
                        status.item.discount
                    ),
                    before: order.saleSettleIsZero(status.charged_before_qty)
                        ? ""
                        : _.str.sprintf(
                              "%s %s",
                              this.env.pos.formatProductQty(status.charged_before_qty),
                              uom
                          ),
                    emptyText:
                        order.sale_settle.mode === "definitive"
                            ? this.env._t(
                                  "Nothing: the remaining quantity is cancelled"
                              )
                            : this.env._t("Nothing now: it stays pending"),
                    charges: status.charges.map((charge) => ({
                        text: this._saleSettleFormatCharge(
                            charge.qty,
                            uom,
                            this._saleSettleDisplayPrice(
                                order,
                                product,
                                charge.price,
                                charge.discount
                            ),
                            charge.discount
                        ),
                        increase: charge.increase,
                    })),
                };
            });
            const pickedUp = order
                .saleSettleGetStatus()
                .some((status) => !order.saleSettleIsZero(status.charged_before_qty));
            const allowed = Boolean(this.env.pos.user.sale_settle_can_cancel);
            const {confirmed, payload} = await this.showPopup(
                "SaleSettleDifferencesPopup",
                {
                    orderName: order.sale_settle.order_name,
                    rows,
                    needsAcceptance: differences.some((status) => status.increase),
                    canCancel: allowed && !pickedUp,
                    cancelBlockedReason:
                        allowed && pickedUp
                            ? this.env._t(
                                  "The sale order cannot be cancelled: it was already partially picked up."
                              )
                            : "",
                }
            );
            if (!confirmed) {
                return false;
            }
            if (payload.decision === "cancel") {
                // The down payment deduction removed by a partial pickup is
                // restored: the customer does not lose the down payment.
                order.saleSettleSetMode("definitive");
                order.sale_settle.decision = "cancel";
                return "cancel";
            }
            if (order.sale_settle.mode === "definitive") {
                order.saleSettleAddConfirmations(
                    "cancel",
                    differences.filter((status) =>
                        order.saleSettleIsZero(
                            status.charged_before_qty + status.charged_ticket_qty
                        )
                    )
                );
            } else {
                order.saleSettleAddConfirmations(
                    "excess",
                    differences.filter(
                        (status) =>
                            status.charged_before_qty + status.charged_ticket_qty >
                                status.ordered_qty &&
                            !order.saleSettleIsZero(
                                status.charged_before_qty +
                                    status.charged_ticket_qty -
                                    status.ordered_qty
                            )
                    )
                );
            }
            order.saleSettleAddConfirmations(
                "price",
                differences.filter((status) => status.increase)
            );
            return "update";
        }

        /**
         * Without sale_settle_ask_differences: the lines keep the price of the
         * sale order and the quantity differences are confirmed one by one.
         *
         * @param {Object} order - the order being paid
         * @returns {Promise<Boolean>} whether the payment can go on
         */
        async _saleSettleConfirmQuantities(order) {
            const changedPrice = order.saleSettleGetChangedPriceLines();
            if (changedPrice.length) {
                await this.showPopup("ErrorPopup", {
                    title: this.env._t("Price or discount changed"),
                    body: _.str.sprintf(
                        this.env._t(
                            "These lines no longer have the price or discount of the sale order: %s. Restore them or remove the lines, otherwise the sale order would not be updated."
                        ),
                        changedPrice
                            .map((line) => line.get_full_product_name())
                            .join(", ")
                    ),
                });
                return false;
            }
            const statuses = order.saleSettleGetStatus();
            if (order.sale_settle.mode === "definitive") {
                const notCharged = statuses.filter((status) =>
                    order.saleSettleIsZero(
                        status.charged_before_qty + status.charged_ticket_qty
                    )
                );
                if (notCharged.length) {
                    const {confirmed} = await this.showPopup("ConfirmPopup", {
                        title: this.env._t("Cancel the remaining quantities"),
                        body: _.str.sprintf(
                            this.env._t(
                                "These lines of the sale order were not charged and their quantity will be cancelled: %s. Do you confirm?"
                            ),
                            notCharged.map((status) => status.item.name).join(", ")
                        ),
                        confirmText: this.env._t("Confirm"),
                        cancelText: this.env._t("Back"),
                    });
                    if (!confirmed) {
                        return false;
                    }
                    order.saleSettleAddConfirmations("cancel", notCharged);
                }
                return true;
            }
            const excess = statuses.filter(
                (status) =>
                    status.charged_before_qty + status.charged_ticket_qty >
                        status.ordered_qty &&
                    !order.saleSettleIsZero(
                        status.charged_before_qty +
                            status.charged_ticket_qty -
                            status.ordered_qty
                    )
            );
            if (excess.length) {
                const {confirmed} = await this.showPopup("ConfirmPopup", {
                    title: this.env._t("Quantity above the ordered one"),
                    body: _.str.sprintf(
                        this.env._t(
                            "More than ordered is being charged for: %s. Do you confirm?"
                        ),
                        excess.map((status) => status.item.name).join(", ")
                    ),
                    confirmText: this.env._t("Confirm"),
                    cancelText: this.env._t("Back"),
                });
                if (!confirmed) {
                    return false;
                }
                order.saleSettleAddConfirmations("excess", excess);
            }
            return true;
        }
    };

Registries.Component.extend(ProductScreen, PosSaleOrderUpdateProductScreen);
