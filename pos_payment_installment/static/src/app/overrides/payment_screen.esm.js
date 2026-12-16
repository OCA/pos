import {PaymentScreen} from "@point_of_sale/app/screens/payment_screen/payment_screen";
import {makeAwaitable} from "@point_of_sale/app/store/make_awaitable_dialog";
import {patch} from "@web/core/utils/patch";
import {InstallmentPopup} from "@pos_payment_installment/app/popup/installment_popup.esm";
import {getInstallmentOptions} from "@pos_payment_installment/app/installment_options.esm";

patch(PaymentScreen.prototype, {
    onMounted() {
        super.onMounted(...arguments);
        // The cashier may have removed the surcharge line on the product screen.
        this.currentOrder.syncInstallmentSurcharge();
    },

    /**
     * The payment lines whose installments were reset while the cashier typed
     * the amount are reviewed before the order is validated: the window of the
     * options opens for each one that has options for its amount now. Cancelling
     * the window stops the validation; a line with no option for its amount
     * stays a single payment, without asking.
     */
    async validateOrder() {
        // Flush the digits still waiting in the numpad buffer.
        this.numberBuffer.capture();
        for (const line of [...this.paymentLines]) {
            if (!line.installmentsToReview) {
                continue;
            }
            const review = line.installmentsToReview;
            line.installmentsToReview = false;
            if (line.amount <= 0) {
                continue;
            }
            const options = getInstallmentOptions(
                review.plan,
                line.amount,
                this.pos.currency.decimal_places,
                this.pos.allowInstallmentSurcharge
            );
            if (options.length < 2) {
                continue;
            }
            const asked = await this.askInstallments(line, review);
            if (!asked) {
                line.installmentsToReview = review;
                return;
            }
        }
        return super.validateOrder(...arguments);
    },

    async addNewPaymentLine() {
        const added = await super.addNewPaymentLine(...arguments);
        if (added) {
            await this.askInstallments(this.currentOrder.get_selected_paymentline());
        }
        return added;
    },

    /**
     * A payment method with an installment plan opens the popup with the
     * options for the amount of the new payment line. Without a plan, or for a
     * terminal that is connected to Odoo, nothing changes.
     *
     * @returns {Promise<Boolean>} Whether the cashier chose an option.
     */
    async askInstallments(line, review = null) {
        const paymentMethod = line?.payment_method_id;
        if (!paymentMethod || paymentMethod.use_payment_terminal) {
            return false;
        }
        const plan = review?.plan || this.pos.getInstallmentPlan(paymentMethod);
        if (!plan || line.amount <= 0) {
            return false;
        }
        const base = line.amount;
        const options = getInstallmentOptions(
            plan,
            base,
            this.pos.currency.decimal_places,
            this.pos.allowInstallmentSurcharge
        );
        const payload = await makeAwaitable(this.dialog, InstallmentPopup, {
            options,
            // The option the cashier had chosen, when it is offered again.
            installments: options.some(
                (option) => option.installments === review?.installments
            )
                ? review.installments
                : line.installments,
        });
        if (!payload) {
            return false;
        }
        line.setInstallments(plan, payload.installments, base, {
            payment_ref_no: payload.nsu,
            payment_method_authcode: payload.authcode,
            card_brand: payload.brand,
        });
        this.numberBuffer.reset();
        return true;
    },
});
