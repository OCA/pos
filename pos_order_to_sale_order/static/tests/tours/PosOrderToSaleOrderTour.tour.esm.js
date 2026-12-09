/** @odoo-module **/
/*
    Copyright (C) 2022-Today GRAP (http://www.grap.coop)
    @author Sylvain LE GAL (https://twitter.com/legalsylvain)
    License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html
*/

import * as Chrome from "@point_of_sale/../tests/pos/tours/utils/chrome_util";
import * as Dialog from "@point_of_sale/../tests/generic_helpers/dialog_util";
import * as FeedbackScreen from "@point_of_sale/../tests/pos/tours/utils/feedback_screen_util";
import * as PaymentScreen from "@point_of_sale/../tests/pos/tours/utils/payment_screen_util";
import * as PosOrderToSaleOrderScreen from "./helpers/PosOrderToSaleOrderMethods.esm";
import * as ProductScreen from "@point_of_sale/../tests/pos/tours/utils/product_screen_util";
import {registry} from "@web/core/registry";

registry.category("web_tour.tours").add("PosOrderToSaleOrderTour", {
    steps: () =>
        [
            Chrome.startPoS(),
            Dialog.confirm("Open Register"),
            ProductScreen.addOrderline("Whiteboard Pen", "1"),
            ProductScreen.addOrderline("Wall Shelf Unit", "1"),
            ProductScreen.addCustomerNote("Product Note"),
            ProductScreen.clickPartnerButton(),
            ProductScreen.clickCustomer("Pos Partner"),
            PosOrderToSaleOrderScreen.clickCreateOrderButton(),
            PosOrderToSaleOrderScreen.clickCreateInvoicedOrderButton(),
            ProductScreen.closePos(),
        ].flat(),
});

registry.category("web_tour.tours").add("PosOrderToSaleOrderOneShotTour", {
    steps: () =>
        [
            Chrome.startPoS(),
            Dialog.confirm("Open Register"),
            ProductScreen.addOrderline("Whiteboard Pen", "1"),
            ProductScreen.addOrderline("Wall Shelf Unit", "1"),
            ProductScreen.addCustomerNote("Product Note"),
            ProductScreen.clickPartnerButton(),
            ProductScreen.clickCustomer("Pos Partner"),
            PosOrderToSaleOrderScreen.clickCreateOrderButton(),
            // Wait until one-shot creation replaces the PoS order.
            ProductScreen.orderIsEmpty(),
            ProductScreen.closePos(),
        ].flat(),
});

registry.category("web_tour.tours").add("PosOrderToSaleOrderValidateTour", {
    steps: () =>
        [
            Chrome.startPoS(),
            Dialog.confirm("Open Register"),
            ProductScreen.addOrderline("Whiteboard Pen", "1"),
            ProductScreen.addOrderline("Wall Shelf Unit", "1"),
            ProductScreen.addCustomerNote("Product Note"),
            ProductScreen.clickPartnerButton(),
            ProductScreen.clickCustomer("Pos Partner"),
            ProductScreen.clickPayButton(),
            PaymentScreen.clickPaymentMethod("Customer Account"),
            PaymentScreen.clickValidate(),
            FeedbackScreen.isShown(),
            {
                content: "Converted order cannot send a POS receipt or edit payment",
                trigger:
                    ".feedback-screen:not(:has(.send-receipt, .edit-order-payment)) " +
                    ".validation:not([disabled])",
            },
            FeedbackScreen.clickNextOrder(),
            ProductScreen.closePos(),
        ].flat(),
});
