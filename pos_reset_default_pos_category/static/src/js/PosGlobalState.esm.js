/** @odoo-module **/
/*
    Copyright 2026 GRAP (https://www.grap.coop).
    License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
*/

import {PosGlobalState} from "point_of_sale.models";
import Registries from "point_of_sale.Registries";

const PosGlobalStateOverload = (PosGlobalState) =>
    class PosGlobalStateOverload extends PosGlobalState {
        add_new_order() {
            const order = super.add_new_order();
            this.env.pos.selectedCategoryId =
                this.env.pos.config.start_category &&
                this.env.pos.config.iface_start_categ_id
                    ? this.env.pos.config.iface_start_categ_id[0]
                    : 0;
            return order;
        }
    };

Registries.Model.extend(PosGlobalState, PosGlobalStateOverload);
