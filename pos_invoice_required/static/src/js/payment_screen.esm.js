/* Copyright 2026 Roberto Fichera
   License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl) */

import {PaymentScreen} from "@point_of_sale/app/screens/payment_screen/payment_screen";
import {patch} from "@web/core/utils/patch";

patch(PaymentScreen.prototype, {
    disableInvoiceBtn() {
        // An order opened before the setting was changed can still be switched on
        return (
            super.disableInvoiceBtn() ||
            (this.pos.config.require_invoice === "required" &&
                this.currentOrder.isToInvoice())
        );
    },
});
