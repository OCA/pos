import * as Chrome from "@point_of_sale/../tests/tours/utils/chrome_util";
import * as Dialog from "@point_of_sale/../tests/tours/utils/dialog_util";
import * as Order from "@point_of_sale/../tests/tours/utils/generic_components/order_widget_util";
import * as PosHr from "@pos_hr/../tests/tours/utils/pos_hr_helpers";
import * as ProductScreen from "@point_of_sale/../tests/tours/utils/product_screen_util";
import * as SelectionPopup from "@point_of_sale/../tests/tours/utils/selection_popup_util";
import {negate, scan_barcode} from "@point_of_sale/../tests/tours/utils/common";
import {registry} from "@web/core/registry";

registry.category("web_tour.tours").add("PosHRAccessRightCashierHidden", {
    steps: () =>
        [
            Chrome.startPoS(),
            PosHr.clickLoginButton(),
            Dialog.confirm("Open Register"),
            ProductScreen.clickDisplayedProduct("Desk Organizer"),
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

registry.category("web_tour.tours").add("PosHRAccessRightDeleteLineCashier", {
    steps: () =>
        [
            Chrome.startPoS(),
            PosHr.clickLoginButton(),
            SelectionPopup.has("Cashier No Delete", {run: "click"}),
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
            {
                content: "backspace is disabled without the Delete Order Line right",
                trigger: 'div.numpad button[value="⌫"]:disabled',
            },
            {
                content: "the backspace key does not delete the line either",
                trigger: "body",
                run: () => {
                    window.dispatchEvent(
                        new KeyboardEvent("keyup", {key: "Backspace"})
                    );
                    window.dispatchEvent(
                        new KeyboardEvent("keyup", {key: "Backspace"})
                    );
                },
            },
            ...Order.hasLine({productName: "Desk Organizer"}),
            PosHr.clickCashierName(),
            SelectionPopup.has("Cashier With Delete Line", {run: "click"}),
            PosHr.cashierNameIs("Cashier With Delete Line"),
            ProductScreen.clickNumpad("⌫"),
            ProductScreen.clickNumpad("⌫"),
            ...Order.doesNotHaveLine(),
            Chrome.endTour(),
        ].flat(),
});

const openPos = () => [
    Chrome.startPoS(),
    PosHr.clickLoginButton(),
    Dialog.confirm("Open Register"),
];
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

addTour("PosHRAccessRightDecimalQuantity", [
    openPos(),
    ProductScreen.clickDisplayedProduct("Desk Organizer"),
    decimalQuantity(["0", ".", "5"]),
    decimalQuantity(["0", ",", "5"]),
    Chrome.endTour(),
]);

addTour("PosHRAccessRightPriceBarcode", [
    openPos(),
    scan_barcode("2305000000004"),
    ProductScreen.selectedOrderlineHas("Magnetic Board", 1, "0.00"),
    Chrome.endTour(),
]);

addTour("PosHRAccessRightCancelOrders", [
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

addTour("PosHRAccessRightMobilePayment", [
    openPos(),
    ProductScreen.clickDisplayedProduct("Desk Organizer"),
    {trigger: ".btn-switchpane.pay-button", run: "click"},
    {trigger: ".product-screen .btn-switchpane.pay-button"},
    Chrome.endTour(),
]);
