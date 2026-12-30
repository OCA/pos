/* global posmodel */
/* Copyright 2026 Roberto Fichera
   License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl) */

import * as Chrome from "@point_of_sale/../tests/pos/tours/utils/chrome_util";
import * as Dialog from "@point_of_sale/../tests/generic_helpers/dialog_util";
import * as PartnerList from "@point_of_sale/../tests/pos/tours/utils/partner_list_util";
import * as PaymentScreen from "@point_of_sale/../tests/pos/tours/utils/payment_screen_util";
import * as ProductScreen from "@point_of_sale/../tests/pos/tours/utils/product_screen_util";
import * as ReceiptScreen from "@point_of_sale/../tests/pos/tours/utils/receipt_screen_util";
import * as TicketScreen from "@point_of_sale/../tests/pos/tours/utils/ticket_screen_util";
import {registry} from "@web/core/registry";

function clickUnselectPartner() {
    return {
        content: "unselect the current customer",
        trigger: ".modal .partner-info.selected button:contains('UNSELECT')",
        run: "click",
    };
}

function addProductTwice(name) {
    return {
        content: `add '${name}' twice before the customer list is answered`,
        trigger: `article.product:contains("${name}")`,
        run: ({anchor}) => {
            anchor.click();
            anchor.click();
        },
    };
}

function singlePartnerListIsShown() {
    return {
        content: "only one customer list is open",
        trigger: ".modal:not(.o_inactive_modal) .partner-list",
        run: async () => {
            // Leave a second list the time to open
            await new Promise((resolve) => setTimeout(resolve, 300));
            const count = document.querySelectorAll(".modal .partner-list").length;
            if (count !== 1) {
                throw new Error(`${count} customer lists are open instead of 1`);
            }
        },
    };
}

function addLineToAnotherOrder(name) {
    return {
        content: "a line added to an order that is not the current one asks nothing",
        trigger: "body",
        run: async () => {
            const currentPartner = posmodel.getOrder().getPartner();
            const product = posmodel.models["product.template"].find(
                (template) => template.name === name
            );
            const order = posmodel.createNewOrder();
            const line = await posmodel.addLineToOrder(
                {product_tmpl_id: product},
                order,
                {},
                false
            );
            if (!line || order.getPartner()) {
                throw new Error("The line should be added without customer");
            }
            if (posmodel.getOrder().getPartner() !== currentPartner) {
                throw new Error("The customer of the current order has changed");
            }
        },
    };
}

registry.category("web_tour.tours").add("pos_customer_required_order_pending", {
    steps: () =>
        [
            Chrome.startPoS(),
            Dialog.confirm("Open Register"),
            // One discard adds none of the waiting products
            addProductTwice("Desk Organizer"),
            singlePartnerListIsShown(),
            Dialog.discard(),
            Dialog.isNot(),
            ProductScreen.orderIsEmpty(),
            // One choice adds all of them
            addProductTwice("Desk Organizer"),
            singlePartnerListIsShown(),
            ProductScreen.clickCustomer("Acme Corporation"),
            Dialog.isNot(),
            ProductScreen.selectedOrderlineHas("Desk Organizer", "2"),
            ProductScreen.customerIsSelected("Acme Corporation"),
            Chrome.endTour(),
        ].flat(),
});

registry.category("web_tour.tours").add("pos_customer_required_order_not_current", {
    steps: () =>
        [
            Chrome.startPoS(),
            Dialog.confirm("Open Register"),
            ProductScreen.isShown(),
            addLineToAnotherOrder("Desk Organizer"),
            Dialog.isNot(),
            Chrome.endTour(),
        ].flat(),
});

registry.category("web_tour.tours").add("pos_customer_required_order", {
    steps: () =>
        [
            Chrome.startPoS(),
            Dialog.confirm("Open Register"),
            // Closing the customer list without choosing adds nothing
            ProductScreen.clickDisplayedProduct("Desk Organizer"),
            PartnerList.isShown(),
            Dialog.discard(),
            Dialog.isNot(),
            ProductScreen.orderIsEmpty(),
            // Choosing a customer adds the product that was clicked
            ProductScreen.clickDisplayedProduct("Desk Organizer"),
            ProductScreen.clickCustomer("Acme Corporation"),
            Dialog.isNot(),
            ProductScreen.selectedOrderlineHas("Desk Organizer", "1"),
            ProductScreen.customerIsSelected("Acme Corporation"),
            // The customer cannot be removed...
            ProductScreen.clickPartnerButton(),
            clickUnselectPartner(),
            Dialog.isNot(),
            ProductScreen.customerIsSelected("Acme Corporation"),
            // ...but can be changed
            ProductScreen.clickPartnerButton(),
            ProductScreen.clickCustomer("Second Customer"),
            Dialog.isNot(),
            ProductScreen.customerIsSelected("Second Customer"),
            Chrome.endTour(),
        ].flat(),
});

registry.category("web_tour.tours").add("pos_customer_required_payment", {
    steps: () =>
        [
            Chrome.startPoS(),
            Dialog.confirm("Open Register"),
            ProductScreen.clickDisplayedProduct("Desk Organizer"),
            Dialog.isNot(),
            ProductScreen.selectedOrderlineHas("Desk Organizer", "1"),
            ProductScreen.clickPayButton(),
            PaymentScreen.clickPaymentMethod("Bank"),
            // Validation is refused until a customer is chosen
            PaymentScreen.clickValidate(),
            Dialog.bodyIs("Please select a customer for this order!"),
            Dialog.cancel(),
            Dialog.isNot(),
            PaymentScreen.isShown(),
            PaymentScreen.clickValidate(),
            Dialog.confirm("Ok"),
            PartnerList.clickPartner("Acme Corporation"),
            Dialog.isNot(),
            PaymentScreen.isShown(),
            PaymentScreen.clickValidate(),
            ReceiptScreen.isShown(),
            ReceiptScreen.clickNextOrder(),
            // The refund takes the customer of the order: nothing is asked
            ProductScreen.clickRefund(),
            TicketScreen.selectOrder("001"),
            ProductScreen.clickNumpad("1"),
            TicketScreen.toRefundTextContains("To Refund: 1"),
            TicketScreen.confirmRefund(),
            PaymentScreen.isShown(),
            PaymentScreen.clickPaymentMethod("Bank"),
            PaymentScreen.clickValidate(),
            ReceiptScreen.isShown(),
            Chrome.endTour(),
        ].flat(),
});
