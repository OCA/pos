import {markRaw, toRaw} from "@odoo/owl";
import {PosStore} from "@point_of_sale/app/store/pos_store";
import {patch} from "@web/core/utils/patch";

patch(PosStore.prototype, {
    async setup() {
        await super.setup(...arguments);
        this.pendingLotEdits = markRaw([]);
    },

    startLotEdit(product, packLotLinesToEdit) {
        const context = {
            productId: product.id,
            product,
            packLotLinesToEdit: toRaw(packLotLinesToEdit),
            popup: null,
            popupConfirmed: false,
            deferredScans: [],
        };
        this.pendingLotEdits.push(context);
        return context;
    },

    endLotEdit(context) {
        const index = this.pendingLotEdits.indexOf(context);
        if (index !== -1) {
            this.pendingLotEdits.splice(index, 1);
        }
        return context.deferredScans.splice(0);
    },

    deferLotScan(productId, code) {
        const context = this.pendingLotEdits.find(
            (candidate) => candidate.productId === productId
        );
        if (!context) {
            return false;
        }
        if (context.popup && !context.popupConfirmed) {
            context.popupConfirmed = true;
            context.popup._lotScanned(code);
        } else {
            context.deferredScans.push(code);
        }
        return true;
    },

    bindLotPopup(packLotLinesToEdit, popup) {
        const context = this.pendingLotEdits.find(
            (candidate) =>
                !candidate.popup &&
                candidate.packLotLinesToEdit === toRaw(packLotLinesToEdit)
        );
        if (!context) {
            return null;
        }
        context.popup = popup;
        if (context.deferredScans.length) {
            context.popupConfirmed = true;
            return context.deferredScans.shift();
        }
        return null;
    },

    async editLots() {
        const context = this.startLotEdit(arguments[0], arguments[1]);
        try {
            return await super.editLots(...arguments);
        } finally {
            for (const code of this.endLotEdit(context)) {
                await this.addLineToCurrentOrder(
                    {product_id: context.product},
                    {code},
                    context.product.needToConfigure()
                );
            }
        }
    },
});
