/* Copyright 2026 Roberto Fichera
   License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl) */

import {PosStore} from "@point_of_sale/app/services/pos_store";
import {patch} from "@web/core/utils/patch";

patch(PosStore.prototype, {
    createNewOrder() {
        const order = super.createNewOrder(...arguments);
        if (this.config.require_invoice === "required") {
            order.setToInvoice(true);
        }
        return order;
    },
});
