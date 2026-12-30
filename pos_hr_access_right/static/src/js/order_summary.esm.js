/*
 * Copyright 2025 Binhex - Adasat Torres de León
 * License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
 */

import {OrderSummary} from "@point_of_sale/app/screens/product_screen/order_summary/order_summary";
import {patch} from "@web/core/utils/patch";

patch(OrderSummary.prototype, {
    /*
     * Mirror the keyboard-input restrictions of pos_access_right, but read the
     * rights from the cashier (employee) when module_pos_hr is enabled, as the
     * other patches of this module do, delete-order-line included.
     */
    _setValue(val) {
        if (!this.pos.config.module_pos_hr) {
            return super._setValue(val);
        }
        const cashier = this.pos.get_cashier()?.raw;
        if (cashier) {
            const {numpadMode} = this.pos;
            // Emptying or zeroing the line deletes it, so it needs the right too.
            if (
                numpadMode === "quantity" &&
                (val === "remove" || val === "" || parseFloat(val) === 0) &&
                !cashier.hasGroupDeleteOrderLine
            ) {
                this.numberBuffer.reset();
                return;
            }
            if (parseFloat(val) < 0 && !cashier.hasGroupNegativeQty) {
                this.numberBuffer.reset();
                return;
            }
            if (numpadMode === "discount" && !cashier.hasGroupDiscount) {
                this.numberBuffer.reset();
                return;
            } else if (numpadMode === "price" && !cashier.hasGroupPriceControl) {
                this.numberBuffer.reset();
                return;
            }
        }
        return super._setValue(val);
    },
    async setLinePrice(line, price) {
        if (!this.pos.config.module_pos_hr) {
            return super.setLinePrice(line, price);
        }
        const cashier = this.pos.get_cashier()?.raw;
        if (cashier && !cashier.hasGroupPriceControl) {
            return;
        }
        return super.setLinePrice(line, price);
    },
});
