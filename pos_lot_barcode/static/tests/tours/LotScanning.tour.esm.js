import * as Chrome from "@point_of_sale/../tests/tours/utils/chrome_util";
import * as Dialog from "@point_of_sale/../tests/tours/utils/dialog_util";
import * as PaymentScreen from "@point_of_sale/../tests/tours/utils/payment_screen_util";
import * as ProductScreen from "@point_of_sale/../tests/tours/utils/product_screen_util";
import * as ReceiptScreen from "@point_of_sale/../tests/tours/utils/receipt_screen_util";
import {simulateBarCode} from "@barcodes/../tests/helpers";
import {registry} from "@web/core/registry";
import {scan_barcode} from "@point_of_sale/../tests/tours/utils/common";

registry.category("web_tour.tours").add("LotScanningTour", {
    steps: () =>
        [
            Chrome.startPoS(),
            Dialog.confirm("Open Register"),

            // Add a product with its Lot
            scan_barcode("10120000515"),
            ProductScreen.selectedOrderlineHas("Lot Product 1"),

            scan_barcode("10120000516"),
            ProductScreen.clickPayButton(),
            PaymentScreen.clickPaymentMethod("Cash"),
            PaymentScreen.clickValidate(),
            ReceiptScreen.trackingMethodIsLot(),
            Chrome.endTour(),
        ].flat(),
});

registry.category("web_tour.tours").add("LotScanningInsteadofInputTour", {
    steps: () =>
        [
            Chrome.startPoS(),
            Dialog.confirm("Open Register"),
            ProductScreen.clickDisplayedProduct("Lot Product 1"),
            scan_barcode("10120000515"),
            ProductScreen.clickPayButton(),
            PaymentScreen.clickPaymentMethod("Cash"),
            PaymentScreen.clickValidate(),
            ReceiptScreen.trackingMethodIsLot(),
        ].flat(),
});

function scanBeforePopupOpens(productName, codes) {
    return {
        content: `scan ${codes.length} barcode(s) before the lot popup opens`,
        trigger: `article.product .product-content .product-name:contains("${productName}")`,
        run: async function () {
            const data = window.posmodel.data;
            const {call, searchRead} = data;
            const gate = Promise.withResolvers();
            const lookups = Promise.withResolvers();
            let count = 0;
            data.call = async function (...args) {
                if (args[0] === "pos.order.line" && args[1] === "get_existing_lots") {
                    await gate.promise;
                }
                return call.apply(this, args);
            };
            data.searchRead = async function (model, ...args) {
                const result = await searchRead.call(this, model, ...args);
                if (model === "stock.lot" && ++count === codes.length) {
                    lookups.resolve();
                }
                return result;
            };
            this.anchor.click();
            for (const code of codes) {
                simulateBarCode([...code, "Enter"]);
            }
            await lookups.promise;
            await new Promise((resolve) => setTimeout(resolve, 0));
            data.call = call;
            data.searchRead = searchRead;
            gate.resolve();
        },
    };
}

function addScanBeforePopupTour(name, productName, codes, checkSteps) {
    registry.category("web_tour.tours").add(name, {
        steps: () =>
            [
                Chrome.startPoS(),
                Dialog.confirm("Open Register"),
                scanBeforePopupOpens(productName, codes),
                ...checkSteps,
            ].flat(),
    });
}

addScanBeforePopupTour(
    "LotScanningBeforePopupTour",
    "Lot Product 1",
    ["10120000515"],
    [
        ProductScreen.selectedOrderlineHas("Lot Product 1"),
        ProductScreen.clickPayButton(),
        PaymentScreen.clickPaymentMethod("Cash"),
        PaymentScreen.clickValidate(),
        ReceiptScreen.trackingMethodIsLot(),
    ]
);

addScanBeforePopupTour(
    "LotScanningMultipleSerialsBeforePopupTour",
    "Serial Product",
    ["10120000517", "10120000518"],
    [
        ProductScreen.checkOrderlinesNumber(1),
        {
            trigger: `.order-container .orderline.selected:has(.product-name:contains("Serial Product")):has(.qty:contains("2.00")):has(li:contains("SN 10120000517")):has(li:contains("SN 10120000518"))`,
        },
    ]
);

addScanBeforePopupTour(
    "LotScanningSingleExistingLotTour",
    "Single Lot Product",
    ["10120000519"],
    [
        ProductScreen.checkOrderlinesNumber(1),
        {
            trigger: `.order-container .orderline.selected:has(.product-name:contains("Single Lot Product")):has(.qty:contains("1.00")):has(li:contains("Lot Number 10120000519"))`,
        },
    ]
);
