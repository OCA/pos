/* Copyright 2026 Roberto Fichera
   License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl) */

import {PosOrder} from "@point_of_sale/app/models/pos_order";
import {patch} from "@web/core/utils/patch";

patch(PosOrder.prototype, {
    setToInvoice(toInvoice) {
        return super.setToInvoice(
            this.config.require_invoice === "required" || toInvoice
        );
    },
    setPartner() {
        const toInvoice = this.isToInvoice();
        super.setPartner(...arguments);
        // Core switches the invoice on for companies
        if (this.config.require_invoice === "no") {
            this.setToInvoice(toInvoice);
        }
    },
});
