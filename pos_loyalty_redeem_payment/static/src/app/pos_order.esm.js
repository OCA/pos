import {PosOrder} from "@point_of_sale/app/models/pos_order";
import {patch} from "@web/core/utils/patch";

patch(PosOrder.prototype, {
    has_redeem_payment_lines() {
        return this.payment_ids.some((payment) => payment.coupon_id);
    },

    wait_for_push_order() {
        return (
            super.wait_for_push_order(...arguments) || this.has_redeem_payment_lines()
        );
    },
});
