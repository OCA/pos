/** @odoo-module **/
/*
    Copyright 2026 BINHEX Systems Solutions S.L. (https://www.binhex.es)
    License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
*/

import {Order, Orderline} from "point_of_sale.models";
import {Gui} from "point_of_sale.Gui";
import Registries from "point_of_sale.Registries";
import core from "web.core";
import utils from "web.utils";

const _t = core._t;

/**
 * The settlement context of an order (RN-01, RN-02) is a plain object saved
 * with the order (export_as_JSON) and sent to the server:
 *   {order_id, order_name, partner_id, mode, lines, confirmations,
 *    removed_down_payments}
 * The server never trusts it: it only proposes links and confirmations.
 *
 * @param {Class} OriginalOrder - the Order class to extend
 * @returns {Class} the extended Order class
 */
const PosSaleOrderUpdateOrder = (OriginalOrder) =>
    class extends OriginalOrder {
        constructor() {
            super(...arguments);
            this.sale_settle = this.sale_settle || false;
        }

        init_from_JSON(json) {
            // Restored as saved: lines are never assigned again (RN-02).
            this.sale_settle = json.sale_settle || false;
            this._saleSettleRestoring = true;
            try {
                super.init_from_JSON(...arguments);
            } finally {
                this._saleSettleRestoring = false;
            }
        }

        export_as_JSON() {
            const json = super.export_as_JSON(...arguments);
            json.sale_settle = this.sale_settle || false;
            return json;
        }

        // ------------------------------------------------------------------
        // Context
        // ------------------------------------------------------------------

        _saleSettleIsActive() {
            return Boolean(
                this.sale_settle &&
                    !this._saleSettleRestoring &&
                    this.pos.config.sale_settle_update_order
            );
        }

        _saleSettleIsDownPayment(product) {
            const downPayment = this.pos.config.down_payment_product_id;
            return Boolean(product && downPayment && product.id === downPayment[0]);
        }

        add_orderline(line) {
            const result = super.add_orderline(...arguments);
            if (
                this._saleSettleRestoring ||
                !this.pos.config.sale_settle_update_order
            ) {
                return result;
            }
            // Only "Settle the order" adds lines natively linked to a sale
            // order line: that is what creates the context (RN-01).
            if (
                line.sale_order_line_id &&
                line.sale_order_origin_id &&
                !line.sale_settle_line_id
            ) {
                this._saleSettleRemember(line);
            }
            this._saleSettleClearConfirmations();
            return result;
        }

        remove_orderline() {
            const result = super.remove_orderline(...arguments);
            if (!this._saleSettleRestoring) {
                this._saleSettleClearConfirmations();
            }
            return result;
        }

        _saleSettleRemember(line) {
            const saleOrder = line.sale_order_origin_id;
            const saleLine = line.sale_order_line_id;
            if (this._saleSettleIsDownPayment(line.get_product())) {
                return;
            }
            if (!this.sale_settle) {
                this.sale_settle = {
                    order_id: saleOrder.id,
                    order_name: saleOrder.name,
                    partner_id: saleOrder.partner_id && saleOrder.partner_id[0],
                    mode: "definitive",
                    decision: "update",
                    lines: [],
                    confirmations: [],
                    removed_down_payments: [],
                };
            }
            if (this.sale_settle.order_id !== saleOrder.id) {
                // A second sale order is settled in a new order (RN-01).
                return;
            }
            if (this.sale_settle.lines.some((item) => item.id === saleLine.id)) {
                return;
            }
            // Read_converted already gives quantities and price in the unit
            // of the product (RN-05).
            this.sale_settle.lines.push({
                id: saleLine.id,
                name: line.get_full_product_name(),
                product_id: line.get_product().id,
                price_unit: saleLine.price_unit,
                discount: saleLine.discount || 0,
                ordered_qty: saleLine.product_uom_qty || 0,
                charged_before_qty: saleLine.qty_invoiced || 0,
            });
        }

        set_partner(partner) {
            const settle = this.sale_settle;
            if (
                settle &&
                !this._saleSettleRestoring &&
                (!partner || partner.id !== settle.partner_id)
            ) {
                Gui.showPopup("ErrorPopup", {
                    title: _t("Sale order settlement"),
                    body: _t(
                        "The customer of a sale order settlement cannot be changed. Use another order for another customer."
                    ),
                });
                return;
            }
            return super.set_partner(...arguments);
        }

        // ------------------------------------------------------------------
        // Proposed links (RN-03, RN-04, RN-05)
        // ------------------------------------------------------------------

        _saleSettleGetCandidates(product, options) {
            if (!this._saleSettleIsActive()) {
                return [];
            }
            if (
                options.refunded_orderline_id ||
                (options.quantity !== undefined && options.quantity <= 0) ||
                !["product", "consu"].includes(product.type) ||
                this._saleSettleIsDownPayment(product)
            ) {
                return [];
            }
            return this.sale_settle.lines.filter(
                (item) => item.product_id === product.id
            );
        }

        async _saleSettleChooseLine(product, candidates) {
            if (candidates.length === 1) {
                return candidates[0];
            }
            const {confirmed, payload} = await Gui.showPopup("SelectionPopup", {
                title: _.str.sprintf(
                    _t("Sale order line for %s"),
                    product.display_name
                ),
                list: candidates.map((item) => ({
                    id: item.id,
                    item,
                    label: _.str.sprintf(
                        _t("Price %s, discount %s%%, ordered %s"),
                        item.price_unit,
                        item.discount,
                        item.ordered_qty
                    ),
                })),
            });
            return confirmed ? payload : null;
        }

        async add_product(product, options = {}) {
            const candidates = this._saleSettleGetCandidates(product, options);
            if (!candidates.length) {
                return super.add_product(...arguments);
            }
            if (options.extras && options.extras.price_manually_set) {
                // Price label: the quantity is not the weight (RN-03, RN-07).
                await Gui.showPopup("ErrorPopup", {
                    title: _t("Sale order settlement"),
                    body: _t(
                        "A price label cannot be linked to the sale order: the line is added without link and the settlement cannot be definitive."
                    ),
                });
                return super.add_product(...arguments);
            }
            const saleLine = await this._saleSettleChooseLine(product, candidates);
            if (!saleLine) {
                // Cancelled: the product is not added (RN-04).
                return;
            }
            return super.add_product(product, {
                ...options,
                merge: false,
                price: saleLine.price_unit,
                discount: saleLine.discount,
                extras: {
                    ...(options.extras || {}),
                    price_automatically_set: true,
                    sale_settle_line_id: saleLine.id,
                },
            });
        }

        // ------------------------------------------------------------------
        // Settlement mode and down payment deduction (RN-06, RN-12)
        // ------------------------------------------------------------------

        _saleSettleGetDeductions() {
            const settle = this.sale_settle;
            return this.get_orderlines().filter(
                (line) =>
                    this._saleSettleIsDownPayment(line.get_product()) &&
                    line.get_quantity() < 0 &&
                    line.sale_order_origin_id &&
                    line.sale_order_origin_id.id === settle.order_id
            );
        }

        saleSettleSetMode(mode) {
            const settle = this.sale_settle;
            if (!settle || settle.mode === mode) {
                return;
            }
            this._saleSettleInternal = true;
            try {
                if (mode === "partial") {
                    const deductions = this._saleSettleGetDeductions();
                    settle.removed_down_payments = deductions.map((line) =>
                        line.export_as_JSON()
                    );
                    for (const line of deductions) {
                        this.remove_orderline(line);
                    }
                } else {
                    for (const json of settle.removed_down_payments || []) {
                        this.add_orderline(
                            Orderline.create({}, {pos: this.pos, order: this, json})
                        );
                    }
                    settle.removed_down_payments = [];
                }
            } finally {
                this._saleSettleInternal = false;
            }
            settle.mode = mode;
            this._saleSettleClearConfirmations();
        }

        // ------------------------------------------------------------------
        // Checks before the payment (RN-07, RN-08, RN-13)
        // ------------------------------------------------------------------

        _saleSettleClearConfirmations() {
            if (this.sale_settle) {
                this.sale_settle.confirmations = [];
                this.sale_settle.decision = "update";
            }
        }

        _saleSettleIsCharged(line) {
            return line.get_quantity() > 0 && !line.refunded_orderline_id;
        }

        _saleSettleGetLinkedId(line) {
            if (line.sale_settle_line_id) {
                return line.sale_settle_line_id;
            }
            return line.sale_order_line_id ? line.sale_order_line_id.id : false;
        }

        saleSettleGetStatus() {
            return this.sale_settle.lines.map((item) => {
                const lines = this.get_orderlines().filter(
                    (line) =>
                        this._saleSettleIsCharged(line) &&
                        this._saleSettleGetLinkedId(line) === item.id
                );
                return {
                    item,
                    lines,
                    ordered_qty: item.ordered_qty,
                    charged_before_qty: item.charged_before_qty,
                    charged_ticket_qty: lines.reduce(
                        (total, line) => total + line.get_quantity(),
                        0
                    ),
                };
            });
        }

        _saleSettleTermsKey(price, discount) {
            const priceDigits = this.pos.dp["Product Price"];
            return [
                utils.round_decimals(price, priceDigits).toFixed(priceDigits),
                utils.round_decimals(discount || 0, 2).toFixed(2),
            ].join("|");
        }

        /**
         * Sale order lines whose charged quantity, price or discount differ
         * from the sale order, grouped by price and discount as the server
         * applies them.
         *
         * @returns {Array} statuses with charges, increase and max_price
         */
        saleSettleGetDifferences() {
            const priceDigits = this.pos.dp["Product Price"];
            return this.saleSettleGetStatus()
                .map((status) => {
                    const item = status.item;
                    const agreedKey = this._saleSettleTermsKey(
                        item.price_unit,
                        item.discount
                    );
                    const agreed = item.price_unit * (1 - (item.discount || 0) / 100);
                    const groups = new Map();
                    let maxPrice = 0;
                    for (const line of status.lines) {
                        const key = this._saleSettleTermsKey(
                            line.get_unit_price(),
                            line.get_discount()
                        );
                        const effective =
                            line.get_unit_price() * (1 - line.get_discount() / 100);
                        const increase = !utils.float_is_zero(
                            Math.max(effective - agreed, 0),
                            priceDigits
                        );
                        if (increase) {
                            maxPrice = Math.max(maxPrice, effective);
                        }
                        const group = groups.get(key) || {
                            price: line.get_unit_price(),
                            discount: line.get_discount(),
                            qty: 0,
                            increase,
                        };
                        group.qty += line.get_quantity();
                        groups.set(key, group);
                    }
                    const total = status.charged_before_qty + status.charged_ticket_qty;
                    const different =
                        !this.saleSettleIsZero(total - status.ordered_qty) ||
                        [...groups.keys()].some((key) => key !== agreedKey);
                    return {
                        ...status,
                        charges: [...groups.values()],
                        different,
                        increase: maxPrice > 0,
                        max_price: maxPrice,
                    };
                })
                .filter((status) => status.different);
        }

        saleSettleGetUnlinkedLines() {
            const productIds = new Set(
                this.sale_settle.lines.map((item) => item.product_id)
            );
            return this.get_orderlines().filter(
                (line) =>
                    this._saleSettleIsCharged(line) &&
                    productIds.has(line.get_product().id) &&
                    !this._saleSettleGetLinkedId(line)
            );
        }

        saleSettleAddConfirmations(kind, statuses) {
            for (const status of statuses) {
                this.sale_settle.confirmations.push({
                    sale_line_id: status.item.id,
                    kind,
                    ordered_qty: status.ordered_qty,
                    charged_before_qty: status.charged_before_qty,
                    charged_ticket_qty: status.charged_ticket_qty,
                    price_unit: status.max_price || 0,
                });
            }
        }

        saleSettleGetDoubleChargedProducts() {
            const charged = this.get_orderlines().filter(
                (line) => this._saleSettleIsCharged(line) && line.sale_order_line_id
            );
            const loaded = new Set(
                charged
                    .filter((line) => !line.sale_settle_line_id)
                    .map((line) => line.sale_order_line_id.id)
            );
            const products = new Set();
            for (const line of this.get_orderlines()) {
                if (line.sale_settle_line_id && loaded.has(line.sale_settle_line_id)) {
                    products.add(line.get_full_product_name());
                }
            }
            return [...products];
        }

        /**
         * Charged lines linked to the sale order whose price or discount no
         * longer match their sale order line: the server would reject the
         * settlement (RN-05, RN-09 b).
         *
         * @returns {Array} order lines
         */
        saleSettleGetChangedPriceLines() {
            const items = new Map(
                this.sale_settle.lines.map((item) => [item.id, item])
            );
            const priceDigits = this.pos.dp["Product Price"];
            return this.get_orderlines().filter((line) => {
                const item = items.get(this._saleSettleGetLinkedId(line));
                return (
                    item &&
                    this._saleSettleIsCharged(line) &&
                    (!utils.float_is_zero(
                        line.get_unit_price() - item.price_unit,
                        priceDigits
                    ) ||
                        !utils.float_is_zero(line.get_discount() - item.discount, 2))
                );
            });
        }

        /**
         * A partial pickup cannot deduct down payments (RN-06, RN-12), e.g.
         * when the sale order is loaded again after choosing the mode.
         *
         * @returns {Boolean}
         */
        saleSettleHasPartialDeductions() {
            return (
                this.sale_settle.mode === "partial" &&
                this._saleSettleGetDeductions().length > 0
            );
        }

        saleSettleIsZero(quantity) {
            return utils.float_is_zero(
                quantity,
                this.pos.dp["Product Unit of Measure"]
            );
        }
    };

Registries.Model.extend(Order, PosSaleOrderUpdateOrder);

/**
 * Proposed link of an order line (DA-04) and lock of the down payment
 * deduction (RN-12).
 *
 * @param {Class} OriginalOrderline - the Orderline class to extend
 * @returns {Class} the extended Orderline class
 */
const PosSaleOrderUpdateOrderline = (OriginalOrderline) =>
    class extends OriginalOrderline {
        constructor() {
            super(...arguments);
            this.sale_settle_line_id = this.sale_settle_line_id || false;
        }

        init_from_JSON(json) {
            super.init_from_JSON(...arguments);
            this.sale_settle_line_id = json.sale_settle_line_id || false;
        }

        export_as_JSON() {
            const json = super.export_as_JSON(...arguments);
            json.sale_settle_line_id = this.sale_settle_line_id || false;
            return json;
        }

        can_be_merged_with(orderline) {
            if (
                (this.sale_settle_line_id || false) !==
                (orderline.sale_settle_line_id || false)
            ) {
                return false;
            }
            return super.can_be_merged_with(...arguments);
        }

        /**
         * The down payment deduction loaded by pos_sale cannot be edited nor
         * removed by the cashier; only the change of mode removes and
         * restores it (RN-06, RN-12).
         *
         * @returns {Boolean} whether this line is a locked deduction
         */
        _saleSettleIsLockedDeduction() {
            const order = this.order;
            return Boolean(
                order &&
                    order.sale_settle &&
                    !order._saleSettleInternal &&
                    !order._saleSettleRestoring &&
                    order.get_orderlines().includes(this) &&
                    order._saleSettleIsDownPayment(this.get_product()) &&
                    this.sale_order_origin_id &&
                    this.sale_order_origin_id.id === order.sale_settle.order_id &&
                    this.get_quantity() < 0
            );
        }

        _saleSettleShowLocked() {
            Gui.showPopup("ErrorPopup", {
                title: _t("Sale order settlement"),
                body: _t(
                    "The down payment deduction of a sale order settlement cannot be modified."
                ),
            });
        }

        set_quantity() {
            if (this._saleSettleIsLockedDeduction()) {
                this._saleSettleShowLocked();
                return false;
            }
            return super.set_quantity(...arguments);
        }

        set_unit_price() {
            if (this._saleSettleIsLockedDeduction()) {
                this._saleSettleShowLocked();
                return;
            }
            return super.set_unit_price(...arguments);
        }

        set_discount() {
            if (this._saleSettleIsLockedDeduction()) {
                this._saleSettleShowLocked();
                return;
            }
            return super.set_discount(...arguments);
        }
    };

Registries.Model.extend(Orderline, PosSaleOrderUpdateOrderline);
