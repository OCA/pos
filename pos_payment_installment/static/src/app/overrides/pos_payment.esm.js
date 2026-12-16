import {PosPayment} from "@point_of_sale/app/models/pos_payment";
import {patch} from "@web/core/utils/patch";
import {floatIsZero, roundDecimals} from "@web/core/utils/numbers";
import {
    getInstallmentOptions,
    getSurchargeAmount,
} from "@pos_payment_installment/app/installment_options.esm";

patch(PosPayment.prototype, {
    setup(vals) {
        super.setup(...arguments);
        this.installments = vals.installments || 1;
        // Client only: the plan and the option the cashier had chosen before
        // the amount typed made them disappear. The payment screen asks again
        // when the order is validated, never while the cashier types.
        this.installmentsToReview = false;
    },

    /**
     * Whether the payment carries interest the store charges: the payment
     * amount includes it and the order has a line for it.
     */
    get hasInstallmentSurcharge() {
        return (
            this.installment_interest_charged_by === "merchant" &&
            this.installment_interest_bearer === "customer" &&
            !floatIsZero(
                this.installment_interest_amount || 0,
                this.pos_order_id.currency.decimal_places
            )
        );
    },

    /**
     * Pay `base` of the order in installments, with the card data the cashier
     * typed (the terminal is not connected to Odoo). The amount of the payment
     * becomes the base plus the interest the store charges, and the order gets
     * the line for that interest.
     */
    setInstallments(plan, installments, amount, card = {}) {
        const order = this.pos_order_id;
        const decimals = order.currency.decimal_places;
        const base = roundDecimals(parseFloat(amount) || 0, decimals);
        const option = this.findInstallmentOption(plan, installments, base);
        const values = {
            installment_plan_id: option ? plan : false,
            installments: option ? option.installments : 1,
            installment_interest_amount: option ? option.interest_amount : 0,
            installment_interest_bearer: option ? option.interest_bearer : false,
            installment_interest_charged_by:
                option && option.interest_bearer === "customer"
                    ? option.interest_charged_by || "provider"
                    : false,
            amount: roundDecimals(base + getSurchargeAmount(option), decimals),
        };
        if (card.payment_ref_no) {
            values.payment_ref_no = card.payment_ref_no;
        }
        if (card.payment_method_authcode) {
            values.payment_method_authcode = card.payment_method_authcode;
        }
        if (card.card_brand) {
            values.card_brand = card.card_brand;
        }
        this.update(values);
        this.installmentsToReview = false;
        order.syncInstallmentSurcharge();
    },

    /**
     * The option of the plan for `installments` and the base amount, if the
     * plan still offers it for that amount.
     */
    findInstallmentOption(plan, installments, base) {
        if (!plan || installments <= 1) {
            return null;
        }
        const options = getInstallmentOptions(
            plan,
            base,
            this.pos_order_id.currency.decimal_places,
            Boolean(this.pos_order_id.config.installment_surcharge_product_id)
        );
        return options.find((candidate) => candidate.installments === installments);
    },

    set_amount(value) {
        if (!this.installment_plan_id || this.installments <= 1) {
            return super.set_amount(...arguments);
        }
        // The cashier types what the payment pays of the order: the interest
        // follows the amount, whoever charges it. The core calls this on every
        // key, with 0 when the cashier erases the amount.
        this.pos_order_id.assert_editable();
        const decimals = this.pos_order_id.currency.decimal_places;
        const base = roundDecimals(parseFloat(value) || 0, decimals);
        if (floatIsZero(base, decimals)) {
            // Nothing to split yet: keep the option for the next digits.
            this.update({amount: 0, installment_interest_amount: 0});
            this.pos_order_id.syncInstallmentSurcharge();
            return;
        }
        if (
            !this.findInstallmentOption(
                this.installment_plan_id,
                this.installments,
                base
            )
        ) {
            // The plan no longer offers the option for this amount (below the
            // minimum installment, for instance): back to a single payment,
            // without the surcharge. The cashier is still typing, so nothing
            // opens: the line is marked and the payment screen asks again when
            // the order is validated.
            const lost = {
                plan: this.installment_plan_id,
                installments: this.installments,
            };
            this.setInstallments(false, 1, base);
            this.installmentsToReview = lost;
            return;
        }
        this.setInstallments(this.installment_plan_id, this.installments, base);
    },

    export_for_printing() {
        const result = super.export_for_printing(...arguments);
        if (this.installments > 1) {
            result.name = `${result.name} ${this.installments}x`;
        }
        return result;
    },
});
