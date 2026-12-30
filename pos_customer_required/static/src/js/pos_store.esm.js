/* Copyright NuoBiT - Eric Antones <eantones@nuobit.com>
   Copyright NuoBiT - Kilian Niubo <kniubo@nuobit.com>
   License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl) */

import {PosStore} from "@point_of_sale/app/services/pos_store";
import {patch} from "@web/core/utils/patch";

patch(PosStore.prototype, {
    async addLineToOrder(vals, order) {
        // Core's customer list only writes on the current order
        if (
            this.config.require_customer === "order" &&
            order === this.getOrder() &&
            !order.getPartner()
        ) {
            // Products added while the list is open wait for the same answer
            this.pendingPartnerSelection ??= this.selectPartner(order).finally(() => {
                this.pendingPartnerSelection = null;
            });
            await this.pendingPartnerSelection;
            if (!order.getPartner()) {
                return;
            }
        }
        return super.addLineToOrder(...arguments);
    },
    setPartnerToCurrentOrder(partner) {
        // The customer can be changed, but not removed
        if (this.config.require_customer === "order" && !partner) {
            return;
        }
        return super.setPartnerToCurrentOrder(...arguments);
    },
});
