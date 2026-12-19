/* global document */
import * as Chrome from "@point_of_sale/../tests/tours/utils/chrome_util";
import * as Dialog from "@point_of_sale/../tests/tours/utils/dialog_util";
import * as PosHr from "@pos_hr/../tests/tours/utils/pos_hr_helpers";

import {registry} from "@web/core/registry";

const CLOSE_POS_POPUP = ".close-pos-popup, .modal-dialog";
const TOTAL_ORDERS = ".total-orders";
const PAYMENT_METHODS_OVERVIEW = ".payment-methods-overview";
const CASH_INPUT = ".cash-input";
const CASH_DIFFERENCE = ".cash-difference";

const CLONE_BUTTON = "button.icon.fa.fa-clone.btn.btn-secondary";
const SECONDARY_BUTTON = "button.button.icon.btn.btn-secondary";

function openClosePosPopup() {
    return [
        Chrome.startPoS(),
        Dialog.confirm("Open Register"),
        Chrome.clickMenuOption("Close Register"),
        {
            trigger: CLOSE_POS_POPUP,
        },
    ];
}

function openClosePosPopupAsEmployee() {
    return [
        Chrome.clickBtn("Open Register"),
        PosHr.loginScreenIsShown(),
        PosHr.clickLoginButton(),
        Dialog.confirm("Open Register"),
        Chrome.clickMenuOption("Close Register"),
        {
            trigger: CLOSE_POS_POPUP,
        },
    ];
}

function assertBlindClosing(root) {
    const totalOrders = root.querySelector(TOTAL_ORDERS);
    const paymentOverview = root.querySelector(PAYMENT_METHODS_OVERVIEW);
    const cloneButton = root.querySelector(CLONE_BUTTON);
    const secondaryButton = root.querySelector(SECONDARY_BUTTON);
    const cashDifference = root.querySelector(CASH_DIFFERENCE);

    if (totalOrders) {
        throw new Error(
            "The total orders section should be hidden for users without closing visibility rights."
        );
    }
    if (paymentOverview) {
        throw new Error(
            "The payment methods overview should be hidden for users without closing visibility rights."
        );
    }
    if (cloneButton) {
        throw new Error(
            "The clone/details button should be hidden for users without closing visibility rights."
        );
    }
    if (secondaryButton) {
        throw new Error(
            "The secondary closing action button should be hidden for users without closing visibility rights."
        );
    }
    if (cashDifference) {
        throw new Error(
            "Payment differences should be hidden for users without closing visibility rights."
        );
    }
    for (const row of root.querySelectorAll(".fs-3")) {
        if (row.querySelectorAll("span").length > 1) {
            throw new Error(
                "Expected payment amounts should be hidden for users without closing visibility rights."
            );
        }
    }
    if (!root.querySelector(CASH_INPUT)) {
        throw new Error(
            "The cash count input should remain visible for users without closing visibility rights."
        );
    }
}

registry
    .category("web_tour.tours")
    .add("pos_blind_session_closing_visible_for_manager", {
        steps: () =>
            [
                ...openClosePosPopup(),

                {
                    trigger: TOTAL_ORDERS,
                },
                {
                    trigger: PAYMENT_METHODS_OVERVIEW,
                },
                {
                    trigger: CLONE_BUTTON,
                },
                {
                    trigger: SECONDARY_BUTTON,
                },
            ].flat(),
    });

registry
    .category("web_tour.tours")
    .add("pos_blind_session_closing_hidden_for_cashier", {
        steps: () =>
            [
                ...openClosePosPopup(),

                {
                    trigger: CLOSE_POS_POPUP,
                    run: function () {
                        const root =
                            document.querySelector(CLOSE_POS_POPUP) || document;
                        assertBlindClosing(root);
                    },
                },
            ].flat(),
    });

registry
    .category("web_tour.tours")
    .add("pos_blind_session_closing_hidden_for_cashier_with_hr", {
        steps: () =>
            [
                ...openClosePosPopupAsEmployee(),

                {
                    trigger: CLOSE_POS_POPUP,
                    run: function () {
                        const root =
                            document.querySelector(CLOSE_POS_POPUP) || document;
                        assertBlindClosing(root);
                    },
                },
            ].flat(),
    });
