/* Copyright apertoso NV- Jos DE GRAEVE <Jos.DeGraeve@apertoso.be>
   Copyright La Louve - Sylvain LE GAL <https://twitter.com/legalsylvain>
   Copyright NuoBiT - Eric Antones <eantones@nuobit.com>
   Copyright NuoBiT - Kilian Niubo <kniubo@nuobit.com>
   License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl) */

import OrderPaymentValidation from "@point_of_sale/app/utils/order_payment_validation";
import {_t} from "@web/core/l10n/translation";
import {ask} from "@point_of_sale/app/utils/make_awaitable_dialog";
import {patch} from "@web/core/utils/patch";

patch(OrderPaymentValidation.prototype, {
    async isOrderValid() {
        if (this.pos.config.require_customer !== "no" && !this.order.getPartner()) {
            const confirmed = await ask(this.pos.dialog, {
                title: _t("An anonymous order cannot be confirmed"),
                body: _t("Please select a customer for this order!"),
            });
            if (confirmed) {
                await this.pos.selectPartner();
            }
            return false;
        }
        return super.isOrderValid(...arguments);
    },
});
