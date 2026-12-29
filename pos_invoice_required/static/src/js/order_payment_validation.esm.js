/* Copyright (C) 2023-Today Level Prime Srl (<http://www.levelprime.com>)
   Copyright 2026 Roberto Fichera
   License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl) */

import {AlertDialog} from "@web/core/confirmation_dialog/confirmation_dialog";
import OrderPaymentValidation from "@point_of_sale/app/utils/order_payment_validation";
import {_t} from "@web/core/l10n/translation";
import {patch} from "@web/core/utils/patch";

patch(OrderPaymentValidation.prototype, {
    async isOrderValid() {
        const mode = this.pos.config.require_invoice;
        const toInvoice = this.order.isToInvoice();
        if (mode === "required" && !toInvoice) {
            this.pos.dialog.add(AlertDialog, {
                title: _t("Invoice Required"),
                body: _t("Please select invoice for this order."),
            });
            return false;
        }
        if (mode === "no" && toInvoice && !(await this.isRefundOfInvoicedOrder())) {
            this.pos.dialog.add(AlertDialog, {
                title: _t("Invoice Not Required"),
                body: _t("Please do not select invoice for this order."),
            });
            return false;
        }
        return super.isOrderValid(...arguments);
    },
    // The refund of an invoiced order always needs its credit note
    async isRefundOfInvoicedOrder() {
        const order = this.order;
        await this.pos.ensureRefundedOrderLoaded(order);
        if (order.refunded_order_id) {
            return order.refunded_order_id.isToInvoice();
        }
        // Not loaded, e.g. offline: trust the invoice option of the refund
        return order.isRefund && Boolean(order.raw.refunded_order_id);
    },
});
