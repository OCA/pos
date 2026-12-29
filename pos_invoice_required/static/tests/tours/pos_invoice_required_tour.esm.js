/* global posmodel */
/* Copyright 2026 Roberto Fichera
   License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl) */

import * as Chrome from "@point_of_sale/../tests/pos/tours/utils/chrome_util";
import * as Dialog from "@point_of_sale/../tests/generic_helpers/dialog_util";
import * as OfflineUtil from "@point_of_sale/../tests/generic_helpers/offline_util";
import * as PaymentScreen from "@point_of_sale/../tests/pos/tours/utils/payment_screen_util";
import * as ProductScreen from "@point_of_sale/../tests/pos/tours/utils/product_screen_util";
import * as ReceiptScreen from "@point_of_sale/../tests/pos/tours/utils/receipt_screen_util";
import * as TicketScreen from "@point_of_sale/../tests/pos/tours/utils/ticket_screen_util";
import {refresh, run} from "@point_of_sale/../tests/generic_helpers/utils";
import {registry} from "@web/core/registry";

function startOrder(partner) {
    return [
        Chrome.startPoS(),
        Dialog.confirm("Open Register"),
        ProductScreen.clickDisplayedProduct("Desk Organizer"),
        ProductScreen.clickPartnerButton(),
        ProductScreen.clickCustomer(partner),
    ].flat();
}

function goToPayment() {
    return [
        ProductScreen.clickPayButton(),
        PaymentScreen.clickPaymentMethod("Bank"),
    ].flat();
}

function validateOrder() {
    return [PaymentScreen.clickValidate(), ReceiptScreen.isShown()].flat();
}

function changeSetting(value) {
    return {
        content: `the setting becomes '${value}' while the till is open`,
        trigger: "body",
        run: () => {
            posmodel.config.require_invoice = value;
        },
    };
}

function invoiceIsOnAndLocked() {
    return {
        content: "the invoice option is on and cannot be changed",
        trigger: ".payment-buttons .js_invoice.highlight[disabled]",
    };
}

function refundInvoicedOrderInModeNo() {
    return [
        startOrder("Private Customer"),
        goToPayment(),
        PaymentScreen.clickInvoiceButton(),
        PaymentScreen.isInvoiceButtonChecked(),
        validateOrder(),
        ReceiptScreen.clickNextOrder(),
        changeSetting("no"),
        // The invoice needs its credit note
        ProductScreen.clickRefund(),
        TicketScreen.selectOrder("001"),
        ProductScreen.clickNumpad("1"),
        TicketScreen.toRefundTextContains("To Refund: 1"),
        TicketScreen.confirmRefund(),
        PaymentScreen.isShown(),
        invoiceIsOnAndLocked(),
    ].flat();
}

function refundedOrderIsNotLoaded() {
    return run(() => {
        const order = posmodel.getOrder();
        if (!order.isRefund || !order.isToInvoice()) {
            throw new Error("The current order should be a refund to invoice");
        }
        if (!order.raw.refunded_order_id || order.refunded_order_id) {
            throw new Error("The refunded order should be known but not loaded");
        }
    }, "the refund is restored without the order it refunds");
}

registry.category("web_tour.tours").add("pos_invoice_required_required", {
    steps: () =>
        [
            startOrder("Private Customer"),
            goToPayment(),
            invoiceIsOnAndLocked(),
            validateOrder(),
            Chrome.endTour(),
        ].flat(),
});

registry.category("web_tour.tours").add("pos_invoice_required_required_open_order", {
    steps: () =>
        [
            startOrder("Private Customer"),
            changeSetting("required"),
            goToPayment(),
            PaymentScreen.isInvoiceButtonUnchecked(),
            PaymentScreen.clickValidate(),
            Dialog.bodyIs("Please select invoice for this order."),
            Dialog.confirm(),
            Dialog.isNot(),
            // The option can be switched on, not off again
            PaymentScreen.clickInvoiceButton(),
            invoiceIsOnAndLocked(),
            validateOrder(),
            Chrome.endTour(),
        ].flat(),
});

registry.category("web_tour.tours").add("pos_invoice_required_no", {
    steps: () =>
        [
            startOrder("Private Customer"),
            goToPayment(),
            PaymentScreen.isInvoiceButtonUnchecked(),
            PaymentScreen.clickInvoiceButton(),
            PaymentScreen.isInvoiceButtonChecked(),
            PaymentScreen.clickValidate(),
            Dialog.bodyIs("Please do not select invoice for this order."),
            Dialog.confirm(),
            Dialog.isNot(),
            PaymentScreen.clickInvoiceButton(),
            PaymentScreen.isInvoiceButtonUnchecked(),
            validateOrder(),
            Chrome.endTour(),
        ].flat(),
});

registry.category("web_tour.tours").add("pos_invoice_required_company_partner", {
    steps: () =>
        [
            startOrder("Business Customer"),
            goToPayment(),
            PaymentScreen.isInvoiceButtonUnchecked(),
            validateOrder(),
            Chrome.endTour(),
        ].flat(),
});

registry.category("web_tour.tours").add("pos_invoice_required_no_refund", {
    steps: () =>
        [
            refundInvoicedOrderInModeNo(),
            PaymentScreen.clickPaymentMethod("Bank"),
            validateOrder(),
            Chrome.endTour(),
        ].flat(),
});

registry.category("web_tour.tours").add("pos_invoice_required_no_refund_offline", {
    steps: () =>
        [
            refundInvoicedOrderInModeNo(),
            // The payment screen would load the refunded order when it is online
            PaymentScreen.clickBack(),
            ProductScreen.isShown(),
            refresh(),
            ProductScreen.isShown(),
            OfflineUtil.setOfflineMode(),
            refundedOrderIsNotLoaded(),
            // The page has reloaded the setting too
            changeSetting("no"),
            goToPayment(),
            validateOrder(),
            OfflineUtil.setOnlineMode(),
            run(() => posmodel.syncAllOrders({throw: true}), "send the refund"),
            Chrome.endTour(),
        ].flat(),
});

registry.category("web_tour.tours").add("pos_invoice_required_no_refund_draft", {
    steps: () =>
        [
            refundInvoicedOrderInModeNo(),
            run(
                () =>
                    posmodel.syncAllOrders({
                        orders: [posmodel.getOrder()],
                        throw: true,
                    }),
                "save the refund on the server"
            ),
            Chrome.endTour(),
        ].flat(),
});

registry.category("web_tour.tours").add("pos_invoice_required_no_refund_fast", {
    steps: () =>
        [
            Chrome.startPoS(),
            Chrome.clickOrders(),
            TicketScreen.selectOrder("002"),
            TicketScreen.loadSelectedOrder(),
            ProductScreen.isShown(),
            refundedOrderIsNotLoaded(),
            ProductScreen.clickFastPaymentButton("Bank"),
            ReceiptScreen.isShown(),
            Chrome.endTour(),
        ].flat(),
});

registry.category("web_tour.tours").add("pos_invoice_required_required_fast", {
    steps: () =>
        [
            startOrder("Private Customer"),
            ProductScreen.clickFastPaymentButton("Bank"),
            ReceiptScreen.isShown(),
            Chrome.endTour(),
        ].flat(),
});
