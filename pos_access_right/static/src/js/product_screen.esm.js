/*
 * Copyright (C) 2016-Today: La Louve (<http://www.lalouve.net/>)
 * @author: Sylvain LE GAL (https://twitter.com/legalsylvain)
 * License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
 */

import {ProductScreen} from "@point_of_sale/app/screens/product_screen/product_screen";
import {patch} from "@web/core/utils/patch";

patch(ProductScreen.prototype, {
    /*
     * In Odoo 16.0 these rights were getters on the NumpadWidget
     * (hasManualDiscount, hasPriceControlRights, hasMinusControlRights,
     * hasDeleteOrderLineRights). Since the Point of Sale refactoring, the
     * numpad is a dumb generic component driven by a list of buttons built
     * here, so we disable the relevant buttons depending on the user groups.
     */
    getNumpadButtons() {
        const buttons = super.getNumpadButtons();
        const user = this.pos.user.raw;
        return buttons.map((button) => {
            if (button.value === "discount" && !user.hasGroupDiscount) {
                return {...button, disabled: true};
            }
            if (button.value === "price" && !user.hasGroupPriceControl) {
                return {...button, disabled: true};
            }
            if (button.value === "-" && !user.hasGroupNegativeQty) {
                return {...button, disabled: true};
            }
            if (button.value === "Backspace" && !user.hasGroupDeleteOrderLine) {
                return {...button, disabled: true};
            }
            return button;
        });
    },
    async _barcodeProductAction(code) {
        if (code.type === "price" && !this.pos.user.raw.hasGroupPriceControl) {
            // Add the product without applying the price embedded in the barcode.
            code = {...code, type: "product"};
        }
        return super._barcodeProductAction(code);
    },
});
