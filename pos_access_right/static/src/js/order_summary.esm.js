/*
 * Copyright 2026 Binhex - Rolando Pérez Rebollo
 * License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
 */

import {OrderSummary} from "@point_of_sale/app/screens/product_screen/order_summary/order_summary";
import {parseFloat} from "@web/views/fields/parsers";
import {patch} from "@web/core/utils/patch";

// Core passes a number instead of a string when "-" is the first key
function toNumber(val) {
    return typeof val === "number" ? val : parseFloat(val);
}

patch(OrderSummary.prototype, {
    _setValue(val) {
        const {numpadMode} = this.pos;
        const user = this.pos.user.raw;
        const isRemoval = val === "remove" || val === "";
        const number = isRemoval ? NaN : toNumber(val);
        if (number < 0 && !user.hasGroupNegativeQty) {
            this.numberBuffer.reset();
            return;
        }
        if (numpadMode === "quantity") {
            // Emptying or zeroing the line deletes it, so it needs the right too.
            if ((isRemoval || number === 0) && !user.hasGroupDeleteOrderLine) {
                // A leading zero may start a decimal quantity: keep it in the buffer
                if (isRemoval) {
                    this.numberBuffer.reset();
                }
                return;
            }
        } else if (numpadMode === "discount" && !user.hasGroupDiscount) {
            this.numberBuffer.reset();
            return;
        } else if (numpadMode === "price" && !user.hasGroupPriceControl) {
            this.numberBuffer.reset();
            return;
        }
        return super._setValue(val);
    },
    async setLinePrice(line, price) {
        if (!this.pos.user.raw.hasGroupPriceControl) {
            return;
        }
        return super.setLinePrice(line, price);
    },
});
