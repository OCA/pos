import * as Chrome from "@point_of_sale/../tests/tours/utils/chrome_util";
import * as Dialog from "@point_of_sale/../tests/tours/utils/dialog_util";
import * as PosHr from "@pos_hr/../tests/tours/utils/pos_hr_helpers";
import * as ProductScreen from "@point_of_sale/../tests/tours/utils/product_screen_util";
import {negate} from "@point_of_sale/../tests/tours/utils/common";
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
