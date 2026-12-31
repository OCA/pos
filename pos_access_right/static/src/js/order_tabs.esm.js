/*
 * Copyright (C) 2016-Today: La Louve (<http://www.lalouve.net/>)
 * @author: Sylvain LE GAL (https://twitter.com/legalsylvain)
 * License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
 */

import {OrderTabs} from "@point_of_sale/app/components/order_tabs/order_tabs";
import {patch} from "@web/core/utils/patch";

patch(OrderTabs.prototype, {
    /*
     * In Odoo 16.0 the "Many Orders" right was handled by TicketScreen's
     * hasNewOrdersControlRights getter. Creating a new order is now done from
     * the OrderTabs "+" button, so we gate it here. The template hides the
     * button when the user lacks the right (see order_tabs.xml).
     */
    get hasNewOrdersControlRights() {
        return this.pos.user.raw.hasGroupMultiOrder;
    },
    newFloatingOrder() {
        if (!this.hasNewOrdersControlRights) {
            return undefined;
        }
        return super.newFloatingOrder();
    },
});
