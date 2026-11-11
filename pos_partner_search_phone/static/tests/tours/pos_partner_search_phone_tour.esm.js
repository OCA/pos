import * as Chrome from "@point_of_sale/../tests/pos/tours/utils/chrome_util";
import * as TicketScreen from "@point_of_sale/../tests/pos/tours/utils/ticket_screen_util";
import {registry} from "@web/core/registry";

registry.category("web_tour.tours").add("SearchOrdersByPhone", {
    steps: () =>
        [
            Chrome.startPoS(),
            Chrome.createFloatingOrder(),
            Chrome.clickOrders(),
            {
                content: "wait for the loading overlay to be gone",
                trigger: "body:not(:has(.pos-loader))",
            },
            {
                content: "type the phone",
                trigger: ".pos-search-bar input",
                run: "edit 600111222",
            },
            {
                content: "the phone option is preselected",
                trigger: '.pos-search-bar .fields li.highlight:contains("Phone")',
            },
            {
                content: "search without choosing any option",
                trigger: ".pos-search-bar input",
                run: "press Enter",
            },
            TicketScreen.nbOrdersIs(1),
            TicketScreen.nthRowContains(1, "Partner Test 1"),
            TicketScreen.selectFilter("Paid"),
            TicketScreen.nthRowContains(1, "Paid"),
            TicketScreen.nthRowContains(1, "Partner Test 1"),
            TicketScreen.nbOrdersIs(1),
            Chrome.endTour(),
        ].flat(),
});
