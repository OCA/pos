/*
 * Copyright 2026 Binhex - Rolando Pérez Rebollo
 * License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
 */

import {OrderSummary} from "@point_of_sale/app/screens/product_screen/order_summary/order_summary";
import {patch} from "@web/core/utils/patch";

patch(OrderSummary.prototype, {
    _setValue(val) {
        const {numpadMode} = this.pos;
        const user = this.pos.user.raw;
        if (parseFloat(val) < 0 && !user.hasGroupNegativeQty) {
            this.numberBuffer.reset();
            return;
        }
        if (numpadMode === "quantity") {
            // Emptying or zeroing the line deletes it, so it needs the right too.
            if (
                (val === "remove" || val === "" || parseFloat(val) === 0) &&
                !user.hasGroupDeleteOrderLine
            ) {
                this.numberBuffer.reset();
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
