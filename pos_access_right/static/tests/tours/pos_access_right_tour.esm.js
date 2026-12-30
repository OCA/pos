import * as Chrome from "@point_of_sale/../tests/tours/utils/chrome_util";
import * as Dialog from "@point_of_sale/../tests/tours/utils/dialog_util";
import * as Order from "@point_of_sale/../tests/tours/utils/generic_components/order_widget_util";
import * as ProductScreen from "@point_of_sale/../tests/tours/utils/product_screen_util";
import {negate} from "@point_of_sale/../tests/tours/utils/common";
import {registry} from "@web/core/registry";

registry.category("web_tour.tours").add("PosAccessRightDeleteOrderHidden", {
    steps: () =>
        [
            Chrome.startPoS(),
            Dialog.confirm("Open Register"),
            ProductScreen.clickDisplayedProduct("Desk Organizer"),
            {
                content: "backspace key with the line selected",
                trigger: "body",
                run: () => {
                    // The tour pointer overlay swallows window key events, so feed the buffer like the numpad does
                    window.posmodel.numberBuffer.sendKey("1");
                    window.posmodel.numberBuffer.capture();
                    window.posmodel.numberBuffer.sendKey("Backspace");
                    window.posmodel.numberBuffer.capture();
                },
            },
            ...Order.hasLine({
                withClass: ".selected",
                productName: "Desk Organizer",
                quantity: "1",
            }),
            Chrome.clickMenuOption("Orders"),
            {
                content: "the open order is listed in the TicketScreen",
                trigger: ".ticket-screen .orders > .order-row",
            },
            {
                content: "delete-order bin is hidden without the Delete Order right",
                trigger: negate(".ticket-screen .delete-button"),
            },
            Chrome.endTour(),
        ].flat(),
});
