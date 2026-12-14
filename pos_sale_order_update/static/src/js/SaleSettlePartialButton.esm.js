/** @odoo-module **/
/*
    Copyright 2026 BINHEX Systems Solutions S.L. (https://www.binhex.es)
    License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
*/

import PosComponent from "point_of_sale.PosComponent";
import ProductScreen from "point_of_sale.ProductScreen";
import Registries from "point_of_sale.Registries";
import {useListener} from "@web/core/utils/hooks";

export class SaleSettlePartialButton extends PosComponent {
    setup() {
        super.setup();
        useListener("click", this.onClick);
    }

    get currentOrder() {
        return this.env.pos.get_order();
    }

    get isPartial() {
        const order = this.currentOrder;
        return Boolean(
            order && order.sale_settle && order.sale_settle.mode === "partial"
        );
    }

    async onClick() {
        const order = this.currentOrder;
        if (!order || !order.sale_settle) {
            await this.showPopup("ErrorPopup", {
                title: this.env._t("Partial pickup"),
                body: this.env._t("Settle a sale order first."),
            });
            return;
        }
        order.saleSettleSetMode(this.isPartial ? "definitive" : "partial");
    }
}

SaleSettlePartialButton.template = "pos_sale_order_update.SaleSettlePartialButton";

ProductScreen.addControlButton({
    component: SaleSettlePartialButton,
    condition: function () {
        return (
            this.env.pos.config.sale_settle_update_order &&
            this.env.pos.config.sale_settle_allow_partial
        );
    },
});

Registries.Component.add(SaleSettlePartialButton);
