import {PosOrder} from "@point_of_sale/app/models/pos_order";
import {patch} from "@web/core/utils/patch";
import {floatIsZero, roundDecimals} from "@web/core/utils/numbers";

patch(PosOrder.prototype, {
    remove_paymentline() {
        const result = super.remove_paymentline(...arguments);
        this.syncInstallmentSurcharge();
        return result;
    },

    /**
     * Keep the surcharge line of the order equal to the interest the store
     * charges on the payments: one line for all of them, removed when no
     * payment charges interest. The total of the order grows by exactly the
     * interest, taxes of the surcharge product included.
     */
    syncInstallmentSurcharge() {
        const product = this.config.installment_surcharge_product_id;
        if (!product || this.finalized) {
            return;
        }
        const decimals = this.currency.decimal_places;
        const surcharge = roundDecimals(
            this.payment_ids.reduce(
                (sum, payment) =>
                    sum +
                    (payment.hasInstallmentSurcharge
                        ? payment.installment_interest_amount
                        : 0),
                0
            ),
            decimals
        );
        const [line, ...extraLines] = this.lines.filter(
            (candidate) => candidate.product_id.id === product.id
        );
        for (const extraLine of extraLines) {
            this.removeOrderline(extraLine);
        }
        if (floatIsZero(surcharge, decimals)) {
            if (line) {
                this.removeOrderline(line);
            }
            return;
        }
        const surchargeLine =
            line ||
            this.models["pos.order.line"].create({
                order_id: this,
                product_id: product,
                qty: 1,
                price_unit: surcharge,
                price_type: "manual",
                tax_ids: product.taxes_id.map((tax) => ["link", tax]),
            });
        surchargeLine.set_unit_price(surcharge);
        for (let attempt = 0; attempt < 3; attempt++) {
            const added = surchargeLine.get_price_with_tax();
            if (!added || floatIsZero(added - surcharge, decimals)) {
                break;
            }
            surchargeLine.set_unit_price(
                (surchargeLine.price_unit * surcharge) / added
            );
        }
        this.recomputeOrderData();
    },
});
