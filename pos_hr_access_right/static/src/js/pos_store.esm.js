/*
 * Copyright 2025 Binhex - Adasat Torres de León
 * License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
 */

import {PosStore} from "@point_of_sale/app/store/pos_store";
import {patch} from "@web/core/utils/patch";

patch(PosStore.prototype, {
    /*
     * In Odoo 16.0 this was gated in TicketScreen._onDeleteOrder, reading the
     * right from the cashier (employee) when module_pos_hr was enabled. The
     * deletion is now triggered through pos.onDeleteOrder, so we gate it here.
     */
    async onDeleteOrder(order) {
        if (
            this.config.module_pos_hr &&
            !this.get_cashier()?.raw?.hasGroupDeleteOrder
        ) {
            return false;
        }
        return super.onDeleteOrder(order);
    },
    async setDiscountFromUI(line, val) {
        if (!this.config.module_pos_hr) {
            return super.setDiscountFromUI(line, val);
        }
        const cashier = this.get_cashier()?.raw;
        if (cashier && !cashier.hasGroupDiscount) {
            return;
        }
        return super.setDiscountFromUI(line, val);
    },
    async deleteOrders(orders, serverIds = []) {
        if (
            this.config.module_pos_hr &&
            !this.get_cashier()?.raw?.hasGroupDeleteOrder
        ) {
            return false;
        }
        return super.deleteOrders(orders, serverIds);
    },
    async pay() {
        if (this.config.module_pos_hr && !this.get_cashier()?.raw?.hasGroupPayment) {
            return;
        }
        return super.pay();
    },
});
