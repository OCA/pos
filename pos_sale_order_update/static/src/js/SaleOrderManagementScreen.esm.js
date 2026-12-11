/** @odoo-module **/
/*
    Copyright 2026 BINHEX Systems Solutions S.L. (https://www.binhex.es)
    License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
*/

import Registries from "point_of_sale.Registries";
import SaleOrderManagementScreen from "pos_sale.SaleOrderManagementScreen";

const PosSaleOrderUpdateSaleOrderManagementScreen = (OriginalScreen) =>
    class extends OriginalScreen {
        async _onClickSaleOrder(event) {
            // One sale order per settlement order (RN-01).
            const order = this.env.pos.get_order();
            const clickedOrder = event.detail;
            if (
                this.env.pos.config.sale_settle_update_order &&
                order &&
                order.sale_settle &&
                clickedOrder &&
                order.sale_settle.order_id !== clickedOrder.id
            ) {
                this.env.pos.add_new_order();
                this.showNotification(
                    this.env._t(
                        "The current order already settles another sale order: a new order has been created."
                    )
                );
            }
            return super._onClickSaleOrder(...arguments);
        }
    };

Registries.Component.extend(
    SaleOrderManagementScreen,
    PosSaleOrderUpdateSaleOrderManagementScreen
);
