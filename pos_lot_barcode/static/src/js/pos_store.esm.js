import {markRaw, toRaw} from "@odoo/owl";
import {PosStore} from "@point_of_sale/app/store/pos_store";
import {patch} from "@web/core/utils/patch";

patch(PosStore.prototype, {
    deferLotScan(productId, code) {
        const context = this.pendingLotEdits?.find(
            (candidate) => candidate.product.id === productId
        );
        if (!context) {
            return false;
        }
        if (context.popup) {
            context.popup._lotScanned(code);
            context.popup = null;
        } else {
            context.deferredScans.push(code);
        }
        return true;
    },

    bindLotPopup(packLotLinesToEdit, popup) {
        const context = this.pendingLotEdits?.find(
            (candidate) =>
                !candidate.popup &&
                candidate.packLotLinesToEdit === toRaw(packLotLinesToEdit)
        );
        if (!context) {
            return [];
        }
        const scans = popup.props.isSingleItem
            ? context.deferredScans.splice(0, 1)
            : context.deferredScans.splice(0);
        context.popup = scans.length ? null : popup;
        return scans;
    },

    async editLots() {
        this.pendingLotEdits ??= markRaw([]);
        const context = {
            product: arguments[0],
            packLotLinesToEdit: toRaw(arguments[1]),
            popup: null,
            deferredScans: [],
        };
        this.pendingLotEdits.push(context);
        let result = null;
        try {
            result = await super.editLots(...arguments);
        } finally {
            this.pendingLotEdits.splice(this.pendingLotEdits.indexOf(context), 1);
            const appliedLots = new Set(
                result?.newPackLotLines?.map((lot) => lot.lot_name)
            );
            for (const code of context.deferredScans) {
                if (!appliedLots.has(code.code)) {
                    await this.addLineToCurrentOrder(
                        {product_id: context.product},
                        {code},
                        context.product.needToConfigure()
                    );
                }
            }
        }
        return result;
    },
});
