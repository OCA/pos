import * as Chrome from "@point_of_sale/../tests/tours/utils/chrome_util";
import * as Dialog from "@point_of_sale/../tests/tours/utils/dialog_util";
import * as NumberPopup from "@point_of_sale/../tests/tours/utils/number_popup_util";
import * as PaymentScreen from "@point_of_sale/../tests/tours/utils/payment_screen_util";
import * as ProductScreen from "@point_of_sale/../tests/tours/utils/product_screen_util";
import * as ReceiptScreen from "@point_of_sale/../tests/tours/utils/receipt_screen_util";
import * as TextInputPopup from "@point_of_sale/../tests/tours/utils/text_input_popup_util";
import {registry} from "@web/core/registry";

function enterVoucherCode(code) {
    return [
        PaymentScreen.clickPaymentMethod("Voucher"),
        TextInputPopup.inputText(code),
        Dialog.confirm(),
    ].flat();
}

function redeemVoucher(code, amount) {
    return [
        ...enterVoucherCode(code),
        NumberPopup.enterValue(amount),
        Dialog.confirm(),
    ].flat();
}

// TEST: Order creation with a single gift card voucher paid as payment method.
// Remaining amount is paid on "Cash". Letter Tray costs 5.28 taxes included.
registry.category("web_tour.tours").add("GiftCardProgramAsRedeemPayment", {
    steps: () =>
        [
            Chrome.startPoS(),
            Dialog.confirm("Open Register"),
            ProductScreen.addOrderline("Letter Tray", "1"),
            ProductScreen.clickPayButton(),
            redeemVoucher("044123456", "1"),
            PaymentScreen.selectedPaymentlineHas("Voucher", "1.00"),
            PaymentScreen.clickPaymentMethod("Cash"),
            PaymentScreen.validateButtonIsHighlighted(true),
            PaymentScreen.clickValidate(),
            ReceiptScreen.totalAmountContains("5.28"),
            ReceiptScreen.clickNextOrder(),
        ].flat(),
});

// TEST: Display error on redeeming an amount greater than allowed by the order
// due amount and the code points.
registry.category("web_tour.tours").add("GiftCardProgramAsRedeemPayment2", {
    steps: () =>
        [
            Chrome.startPoS(),
            ProductScreen.addOrderline("Letter Tray", "1"),
            ProductScreen.clickPayButton(),
            redeemVoucher("044123456", "100"),
            Dialog.is({title: "Error"}),
            Dialog.confirm(),
            PaymentScreen.emptyPaymentlines("5.28"),
        ].flat(),
});

// TEST: Order creation with multiple gift cards vouchers paid as payment method.
// A voucher cannot be used twice in the same order.
registry.category("web_tour.tours").add("MultipleGiftCardsAsRedeemPayment", {
    steps: () =>
        [
            Chrome.startPoS(),
            Dialog.confirm("Open Register"),
            ProductScreen.addOrderline("Letter Tray", "1"),
            ProductScreen.clickPayButton(),
            redeemVoucher("044123456", "1"),
            PaymentScreen.selectedPaymentlineHas("Voucher", "1.00"),
            enterVoucherCode("044123456"),
            {
                content: "the voucher already used in the order is rejected",
                trigger: ".o_notification:contains('already been scanned')",
            },
            redeemVoucher("044123457", "4.28"),
            PaymentScreen.selectedPaymentlineHas("Voucher", "4.28"),
            PaymentScreen.validateButtonIsHighlighted(true),
            PaymentScreen.clickValidate(),
            ReceiptScreen.totalAmountContains("5.28"),
            ReceiptScreen.clickNextOrder(),
        ].flat(),
});
