/*
 * Copyright 2026 Binhex - Rolando Pérez Rebollo
 * License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
 */

import {TicketScreen} from "@point_of_sale/app/screens/ticket_screen/ticket_screen";
import {patch} from "@web/core/utils/patch";

patch(TicketScreen.prototype, {
    shouldHideDeleteButton(order) {
        if (
            this.pos.config.module_pos_hr &&
            !this.pos.get_cashier()?.raw?.hasGroupDeleteOrder
        ) {
            return true;
        }
        return super.shouldHideDeleteButton(order);
    },
});
