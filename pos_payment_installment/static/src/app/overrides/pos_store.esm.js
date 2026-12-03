import {PosStore} from "@point_of_sale/app/store/pos_store";
import {patch} from "@web/core/utils/patch";

patch(PosStore.prototype, {
    /**
     * The installment plan of a payment method, if there is one.
     */
    /**
     * The options the store charges for need the surcharge product of the
     * configuration: without it they are not offered.
     */
    get allowInstallmentSurcharge() {
        return Boolean(this.config.installment_surcharge_product_id);
    },

    getInstallmentPlan(paymentMethod) {
        return this.models["payment.installment.plan"]?.find((plan) =>
            plan.pos_payment_method_ids.some((method) => method.id === paymentMethod.id)
        );
    },
});
