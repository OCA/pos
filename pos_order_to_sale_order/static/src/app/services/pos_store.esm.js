/** @odoo-module **/

import {PosStore} from "@point_of_sale/app/services/pos_store";
import {patch} from "@web/core/utils/patch";

patch(PosStore.prototype, {
    /**
     * Finish core feedback navigation first, then drop the local draft.
     * Deleting before super.orderDone would break order.setScreenData().
     */
    orderDone(order) {
        const converted = order?.uiState?.saleOrderConverted && !order.isSynced;
        const result = super.orderDone(...arguments);
        if (converted) {
            this.data.localDeleteCascade(order);
        }
        return result;
    },

    /**
     * Converted orders have no server pos.order; editing payments is invalid.
     */
    canEditPayment(order) {
        if (order?.uiState?.saleOrderConverted) {
            return false;
        }
        return super.canEditPayment(...arguments);
    },

    /**
     * Local draft already turned into a sale.order: must not sync as pos.order.
     */
    _isConvertedUnsyncedPosOrder(order) {
        return Boolean(order?.uiState?.saleOrderConverted && !order.isSynced);
    },

    /**
     * Never queue sale-order-converted drafts for POS sync.
     *
     * On remove=true, core also queues a server delete. Converted unsynced
     * drafts have no server row, so clear them via removePendingOrder instead.
     */
    addPendingOrder(orderIds, remove = false) {
        const ids = orderIds || [];
        if (remove) {
            const toRemoveFromServer = [];
            for (const id of ids) {
                const order = this.models["pos.order"].get(id);
                if (this._isConvertedUnsyncedPosOrder(order)) {
                    this.removePendingOrder(order);
                } else {
                    toRemoveFromServer.push(id);
                }
            }
            if (!toRemoveFromServer.length) {
                return;
            }
            return super.addPendingOrder(toRemoveFromServer, true);
        }
        const filteredIds = ids.filter((id) => {
            const order = this.models["pos.order"].get(id);
            return !this._isConvertedUnsyncedPosOrder(order);
        });
        if (!filteredIds.length) {
            return;
        }
        return super.addPendingOrder(filteredIds, false);
    },

    /**
     * Remove a converted order from IndexedDB but keep it in memory for the
     * receipt screen. Prevents a page reload from restoring a paid draft that
     * would sync as a real pos.order after the sale order already exists.
     */
    async forgetConvertedOrderFromIndexedDB(order) {
        const toDelete = [["pos.order", order.uuid]];
        for (const line of order.lines || []) {
            if (line?.uuid) {
                toDelete.push(["pos.order.line", line.uuid]);
            }
        }
        for (const payment of order.payment_ids || []) {
            if (payment?.uuid) {
                toDelete.push(["pos.payment", payment.uuid]);
            }
        }
        await this.data.indexedDBMutex.exec(() =>
            Promise.all(
                toDelete.map(([model, uuid]) =>
                    this.data.deleteRecordsInIndexedDB(model, [uuid])
                )
            )
        );
    },
});
