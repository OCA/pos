/** @odoo-module **/

import {FeedbackScreen} from "@point_of_sale/app/screens/feedback_screen/feedback_screen";
import {patch} from "@web/core/utils/patch";

patch(FeedbackScreen.prototype, {
    get canSendReceipt() {
        // A converted order has no server pos.order to send a receipt for.
        return this.pos.canSendReceipt && !this.currentOrder?.uiState?.saleOrderConverted;
    },

    clickSend() {
        if (this.canSendReceipt) {
            return super.clickSend(...arguments);
        }
    },
});
