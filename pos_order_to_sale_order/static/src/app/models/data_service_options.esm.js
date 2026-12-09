/** @odoo-module **/

import {DataServiceOptions} from "@point_of_sale/app/models/data_service_options";
import {patch} from "@web/core/utils/patch";

patch(DataServiceOptions.prototype, {
    get databaseTable() {
        const tables = super.databaseTable;
        const orderForRecord = {
            "pos.order": (order) => order,
            "pos.order.line": (line) => line.order_id,
            "pos.payment": (payment) => payment.pos_order_id,
        };
        for (const [model, getOrder] of Object.entries(orderForRecord)) {
            const condition = tables[model].condition;
            tables[model].condition = (record) =>
                getOrder(record)?.uiState?.saleOrderConverted || condition(record);
        }
        return tables;
    },
});
