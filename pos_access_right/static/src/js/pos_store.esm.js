/*
 * Copyright (C) 2016-Today: La Louve (<http://www.lalouve.net/>)
 * @author: Sylvain LE GAL (https://twitter.com/legalsylvain)
 * License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
 */

import {PosStore} from "@point_of_sale/app/store/pos_store";
import {patch} from "@web/core/utils/patch";

patch(PosStore.prototype, {
    /*
     * In Odoo 16.0 the order deletion was gated in TicketScreen._onDeleteOrder.
     * The deletion is now triggered from the UI through pos.onDeleteOrder, so
     * we gate it here instead.
     */
    async onDeleteOrder(order) {
        if (!this.user.raw.hasGroupDeleteOrder) {
            return false;
        }
        return super.onDeleteOrder(order);
    },
    async setDiscountFromUI(line, val) {
        if (!this.user.raw.hasGroupDiscount) {
            return;
        }
        return super.setDiscountFromUI(line, val);
    },
    async deleteOrders(orders, serverIds = []) {
        if (!this.user.raw.hasGroupDeleteOrder) {
            return false;
        }
        return super.deleteOrders(orders, serverIds);
    },
    async pay() {
        if (!this.user.raw.hasGroupPayment) {
            return;
        }
        return super.pay();
    },
});
