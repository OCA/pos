import {AlertDialog} from "@web/core/confirmation_dialog/confirmation_dialog";
import {NumberPopup} from "@point_of_sale/app/utils/input_popups/number_popup";
import {PaymentScreen} from "@point_of_sale/app/screens/payment_screen/payment_screen";
import {TextInputPopup} from "@point_of_sale/app/utils/input_popups/text_input_popup";
import {_t} from "@web/core/l10n/translation";
import {makeAwaitable} from "@point_of_sale/app/store/make_awaitable_dialog";
import {parseFloat as parseNumber} from "@web/views/fields/parsers";
import {patch} from "@web/core/utils/patch";

patch(PaymentScreen.prototype, {
    updateSelectedPaymentline() {
        // Disallow payment line editing
        if (this.selectedPaymentLine?.coupon_id) {
            return;
        }
        return super.updateSelectedPaymentline(...arguments);
    },

    async addNewPaymentLine(paymentMethod) {
        const order = this.currentOrder;
        if (
            paymentMethod.used_for_loyalty_program &&
            order.get_subtotal() > 0 &&
            order.get_due() > 0
        ) {
            return await this.applyProgramAsPaymentMethod(paymentMethod);
        }
        return await super.addNewPaymentLine(...arguments);
    },

    async _postPushOrderResolve(order, order_server_ids) {
        if (order.has_redeem_payment_lines()) {
            const payload = await this.pos.data.call(
                "pos.order",
                "get_loy_card_reports_from_order",
                [order_server_ids]
            );
            // The report service is set up by the pos_loyalty patch of this screen
            for (const [reportId, cardIds] of Object.entries(
                payload?.coupon_report || {}
            )) {
                await this.report.doAction(reportId, cardIds);
            }
        }
        return await super._postPushOrderResolve(...arguments);
    },

    async isValidCode(code, paymentMethod) {
        const order = this.currentOrder;
        return await this.pos.data.call(
            "pos.config",
            "use_coupon_code",
            [
                [this.pos.config.id],
                code,
                order.date_order,
                order.get_partner()?.id || false,
                order.pricelist_id?.id || false,
            ],
            {context: {payment_method_id: paymentMethod.id}}
        );
    },

    // If voucher code has already been activated,
    // we cannot used twice in same or different orders without being processed.
    // First we have to process the order and then use it again.
    codeIsDuplicated(code) {
        return this.pos.models["pos.order"]
            .filter((order) => !order.finalized || order.isUnsyncedPaid)
            .some((order) =>
                order.payment_ids.some((line) => line.coupon_id?.code === code)
            );
    },

    async insertAndValidateCode(paymentMethod) {
        const code = (
            await makeAwaitable(this.dialog, TextInputPopup, {
                title: _t("Enter Code"),
                placeholder: _t("Gift Card"),
            })
        )?.trim();
        if (!code) {
            return false;
        }
        if (this.codeIsDuplicated(code)) {
            this.notification.add(
                _t(
                    "That coupon code has already been scanned and activated. Please, process pending orders."
                ),
                {type: "danger"}
            );
            return false;
        }
        const {successful, payload} = await this.isValidCode(code, paymentMethod);
        if (!successful) {
            this.notification.add(payload.error_message, {type: "danger"});
            return false;
        }
        return {payload, code};
    },

    async insertAmountToRedeem(maxVoucherAmount) {
        const formatCurrency = this.env.utils.formatCurrency;
        const rawAmount = await makeAwaitable(this.dialog, NumberPopup, {
            title: _t(
                "Set amount to redeem, up to %s",
                formatCurrency(maxVoucherAmount)
            ),
        });
        if (rawAmount === undefined) {
            return 0;
        }
        let amount = NaN;
        try {
            amount = this.env.utils.roundCurrency(parseNumber(rawAmount));
        } catch {
            // Not a number, handled below
        }
        if (amount > 0 && amount <= maxVoucherAmount) {
            return amount;
        }
        this.dialog.add(AlertDialog, {
            title: _t("Error"),
            body: _t(
                "You tried to redeem %s, but maximum for this gift card in this order is %s",
                isNaN(amount) ? rawAmount : formatCurrency(amount),
                formatCurrency(maxVoucherAmount)
            ),
        });
        return 0;
    },

    getLocalCard(code, payload) {
        const LoyaltyCard = this.pos.models["loyalty.card"];
        const card = LoyaltyCard.get(payload.coupon_id);
        if (card) {
            card.update({points: payload.points});
            return card;
        }
        return LoyaltyCard.create({
            id: payload.coupon_id,
            code: code,
            program_id: this.pos.models["loyalty.program"].get(payload.program_id),
            partner_id: this.pos.models["res.partner"].get(payload.coupon_partner_id),
            points: payload.points,
        });
    },

    // Only valid for voucher and gift card programs
    async applyProgramAsPaymentMethod(paymentMethod) {
        const result = await this.insertAndValidateCode(paymentMethod);
        if (!result) {
            return false;
        }
        const {payload, code} = result;
        const order = this.currentOrder;
        const maxCouponValue = this.env.utils.roundCurrency(
            Math.min(order.get_due(), payload.points)
        );
        const amount = await this.insertAmountToRedeem(maxCouponValue);
        if (!amount) {
            return false;
        }
        const newPaymentLine = order.add_paymentline(paymentMethod);
        if (!newPaymentLine) {
            this.dialog.add(AlertDialog, {
                title: _t("Error"),
                body: _t("There is already an electronic payment in progress."),
            });
            return false;
        }
        newPaymentLine.set_amount(amount);
        newPaymentLine.update({coupon_id: this.getLocalCard(code, payload)});
        this.numberBuffer.reset();
        return true;
    },
});
