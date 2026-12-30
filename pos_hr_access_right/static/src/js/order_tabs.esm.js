/*
 * Copyright 2025 Binhex - Adasat Torres de León
 * License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
 */

import {OrderTabs} from "@point_of_sale/app/components/order_tabs/order_tabs";
import {patch} from "@web/core/utils/patch";

patch(OrderTabs.prototype, {
    /*
     * In Odoo 16.0 the "Many Orders" right was handled by TicketScreen's
     * hasNewOrdersControlRights getter, reading from the cashier (employee)
     * when module_pos_hr was enabled. Creating a new order is now done from the
     * OrderTabs "+" button; the base module hides it depending on this getter.
     */
    get hasNewOrdersControlRights() {
        if (this.pos.config.module_pos_hr) {
            return this.pos.get_cashier()?.raw?.hasGroupMultiOrder;
        }
        return super.hasNewOrdersControlRights;
    },
});
