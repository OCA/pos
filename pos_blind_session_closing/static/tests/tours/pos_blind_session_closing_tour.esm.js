import * as CashierSelectionPopup from "@pos_hr/../tests/tours/utils/cashier_selection_popup_util";
import * as Chrome from "@point_of_sale/../tests/pos/tours/utils/chrome_util";
import * as Dialog from "@point_of_sale/../tests/generic_helpers/dialog_util";
import * as PosHr from "@pos_hr/../tests/tours/utils/pos_hr_helpers";

import {registry} from "@web/core/registry";

const CLOSE_POS_POPUP = ".close-pos-popup";
const TOTAL_ORDERS = ".total-orders";
const PAYMENT_METHODS_OVERVIEW = ".payment-methods-overview";
const CASH_INPUT = ".cash-input";
const CASH_DIFFERENCE = ".cash-difference";
const PAYMENTS_BUTTON = "button[data-icon='payments']";
const DAILY_SALE_BUTTON = "button[title*='Download']";

function assertBlindClosing(root) {
    if (root.querySelector(TOTAL_ORDERS)) {
        throw new Error(
            "The total orders section should be hidden for users without closing visibility rights."
        );
    }
    if (root.querySelector(PAYMENT_METHODS_OVERVIEW)) {
        throw new Error(
            "The payment methods overview should be hidden for users without closing visibility rights."
        );
    }
    if (root.querySelector(PAYMENTS_BUTTON)) {
        throw new Error(
            "The cash details button should be hidden for users without closing visibility rights."
        );
    }
    if (root.querySelector(DAILY_SALE_BUTTON)) {
        throw new Error(
            "The daily sale button should be hidden for users without closing visibility rights."
        );
    }
    if (root.querySelector(CASH_DIFFERENCE)) {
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

function openClosePosPopupAsEmployee(employeeName) {
    return [
        Chrome.clickBtn("Open Register"),
        ...PosHr.loginScreenIsShown(),
        ...PosHr.clickLoginButton(),
        ...CashierSelectionPopup.has(employeeName, {run: "click"}),
        Dialog.confirm("Open Register"),
        Chrome.clickMenuOption("Close Register"),
        {
            trigger: CLOSE_POS_POPUP,
        },
    ];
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
                    trigger: PAYMENTS_BUTTON,
                },
                {
                    trigger: DAILY_SALE_BUTTON,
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
                    run() {
                        const root =
                            document.querySelector(CLOSE_POS_POPUP) || document;
                        assertBlindClosing(root);
                    },
                },
            ].flat(),
    });

registry
    .category("web_tour.tours")
    .add("pos_blind_session_closing_hr_hidden_for_employee_without_user", {
        steps: () =>
            [
                ...openClosePosPopupAsEmployee("Blind Employee Without User"),

                {
                    trigger: CLOSE_POS_POPUP,
                    run() {
                        const root =
                            document.querySelector(CLOSE_POS_POPUP) || document;
                        assertBlindClosing(root);
                    },
                },
            ].flat(),
    });

registry
    .category("web_tour.tours")
    .add("pos_blind_session_closing_hr_visible_for_employee_with_group", {
        steps: () =>
            [
                ...openClosePosPopupAsEmployee("Blind Employee With Group"),

                {
                    trigger: TOTAL_ORDERS,
                },
                {
                    trigger: CASH_DIFFERENCE,
                },
                {
                    trigger: PAYMENTS_BUTTON,
                },
                {
                    trigger: DAILY_SALE_BUTTON,
                },
            ].flat(),
    });
