/*
 * Copyright (C) 2016-Today: La Louve (<http://www.lalouve.net/>)
 * @author: Sylvain LE GAL (https://twitter.com/legalsylvain)
 * License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
 */

import {ActionpadWidget} from "@point_of_sale/app/screens/product_screen/action_pad/action_pad";
import {patch} from "@web/core/utils/patch";

patch(ActionpadWidget.prototype, {
    get hasPaymentControlRights() {
        return this.pos.user.raw.hasGroupPayment;
    },
});
