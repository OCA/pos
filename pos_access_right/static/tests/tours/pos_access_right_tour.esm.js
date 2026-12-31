import * as Chrome from "@point_of_sale/../tests/tours/utils/chrome_util";
import * as Dialog from "@point_of_sale/../tests/tours/utils/dialog_util";
import * as Order from "@point_of_sale/../tests/tours/utils/generic_components/order_widget_util";
import * as ProductScreen from "@point_of_sale/../tests/tours/utils/product_screen_util";
import {negate, scan_barcode} from "@point_of_sale/../tests/tours/utils/common";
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

const openPos = () => [Chrome.startPoS(), Dialog.confirm("Open Register")];
const typeKeys = (keys) => ({
    trigger: "body",
    run: () => {
        window.posmodel.numberBuffer.reset();
        for (const key of keys) {
            window.posmodel.numberBuffer.sendKey(key);
            window.posmodel.numberBuffer.capture();
        }
    },
});
const decimalQuantity = (keys) => [
    typeKeys(keys),
    ...Order.hasLine({
        withClass: ".selected",
        productName: "Desk Organizer",
        quantity: "0.5",
    }),
];
const addTour = (name, steps) =>
    registry.category("web_tour.tours").add(name, {steps: () => steps.flat(Infinity)});

addTour("PosAccessRightDecimalQuantity", [
    openPos(),
    ProductScreen.clickDisplayedProduct("Desk Organizer"),
    decimalQuantity(["0", ".", "5"]),
    decimalQuantity(["0", ",", "5"]),
    Chrome.endTour(),
]);

addTour("PosAccessRightPriceBarcode", [
    openPos(),
    scan_barcode("2305000000004"),
    ProductScreen.selectedOrderlineHas("Magnetic Board", 1, "0.00"),
    Chrome.endTour(),
]);

addTour("PosAccessRightCancelOrders", [
    openPos(),
    ProductScreen.clickDisplayedProduct("Desk Organizer"),
    {
        trigger: "body",
        run: async () => {
            const pos = window.posmodel;
            const order = pos.get_order();
            const lineCount = order.lines.length;
            await pos.deleteOrders([order]);
            if (!lineCount || pos.get_order()?.lines.length !== lineCount) {
                throw new Error("The draft order was deleted");
            }
        },
    },
    Chrome.endTour(),
]);

addTour("PosAccessRightMobilePayment", [
    openPos(),
    ProductScreen.clickDisplayedProduct("Desk Organizer"),
    {trigger: ".btn-switchpane.pay-button", run: "click"},
    {trigger: ".product-screen .btn-switchpane.pay-button"},
    Chrome.endTour(),
]);
