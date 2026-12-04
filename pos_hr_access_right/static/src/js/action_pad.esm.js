/*
 * Copyright 2025 Binhex - Adasat Torres de León
 * License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
 */

import {ActionpadWidget} from "@point_of_sale/app/screens/product_screen/action_pad/action_pad";
import {patch} from "@web/core/utils/patch";

patch(ActionpadWidget.prototype, {
    get hasPaymentControlRights() {
        if (this.pos.config.module_pos_hr) {
            return this.pos.get_cashier()?.raw?.hasGroupPayment;
        }
        return super.hasPaymentControlRights;
    },
});
