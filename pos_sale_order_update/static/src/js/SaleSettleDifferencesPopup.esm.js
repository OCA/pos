/** @odoo-module **/
/*
    Copyright 2026 BINHEX Systems Solutions S.L. (https://www.binhex.es)
    License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
*/

import AbstractAwaitablePopup from "point_of_sale.AbstractAwaitablePopup";
import Registries from "point_of_sale.Registries";

const {useState} = owl;

/**
 * Differences between the order and the sale order being settled, with the
 * decision of the cashier: update the sale order, or sell everything in the
 * Point of Sale and cancel the sale order. A price above the agreed one needs
 * the acceptance of the customer.
 *
 * Props: rows (see Order.saleSettleGetDifferences), needsAcceptance,
 * canCancel, cancelBlockedReason.
 */
export class SaleSettleDifferencesPopup extends AbstractAwaitablePopup {
    setup() {
        super.setup();
        this.state = useState({accepted: false});
        this.decision = "update";
    }

    get canUpdate() {
        return !this.props.needsAcceptance || this.state.accepted;
    }

    async choose(decision) {
        if (decision === "update" && !this.canUpdate) {
            return;
        }
        this.decision = decision;
        await this.confirm();
    }

    async getPayload() {
        return {decision: this.decision, accepted: this.state.accepted};
    }
}

SaleSettleDifferencesPopup.template =
    "pos_sale_order_update.SaleSettleDifferencesPopup";

Registries.Component.add(SaleSettleDifferencesPopup);
