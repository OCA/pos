/*
 * Copyright 2025 Binhex - Adasat Torres de León
 * License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
 */

import {ProductScreen} from "@point_of_sale/app/screens/product_screen/product_screen";
import {patch} from "@web/core/utils/patch";

patch(ProductScreen.prototype, {
    /*
     * In Odoo 16.0 these rights were getters on the NumpadWidget
     * (hasManualDiscount, hasMinusControlRights, hasPriceControlRights). When
     * module_pos_hr is enabled, the rights are read from the cashier (employee)
     * instead of the logged-in user. The numpad is now driven by a list of
     * buttons, so we disable the relevant ones here. Backspace (delete order
     * line) is checked against the active cashier as well.
     */
    getNumpadButtons() {
        const buttons = super.getNumpadButtons();
        if (!this.pos.config.module_pos_hr) {
            return buttons;
        }
        const cashier = this.pos.get_cashier()?.raw;
        return buttons.map((button) => {
            if (button.value === "discount") {
                return {
                    ...button,
                    disabled: button.disabled || !cashier?.hasGroupDiscount,
                };
            }
            if (button.value === "price") {
                return {
                    ...button,
                    disabled: button.disabled || !cashier?.hasGroupPriceControl,
                };
            }
            if (button.value === "-") {
                return {
                    ...button,
                    disabled: button.disabled || !cashier?.hasGroupNegativeQty,
                };
            }
            if (button.value === "Backspace") {
                return {
                    ...button,
                    disabled: button.disabled || !cashier?.hasGroupDeleteOrderLine,
                };
            }
            return button;
        });
    },
    async _barcodeProductAction(code) {
        if (!this.pos.config.module_pos_hr) {
            return super._barcodeProductAction(code);
        }
        const cashier = this.pos.get_cashier()?.raw;
        if (cashier && code.type === "price" && !cashier.hasGroupPriceControl) {
            // Add the product without applying the price embedded in the barcode.
            code = {...code, type: "product"};
        }
        return super._barcodeProductAction(code);
    },
});
