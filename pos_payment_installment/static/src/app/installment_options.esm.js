import {roundDecimals} from "@web/core/utils/numbers";

function buildOption(
    amount,
    decimals,
    installments,
    interestPercent = 0,
    interestBearer = "customer",
    interestChargedBy = "provider"
) {
    const interestAmount = roundDecimals((amount * interestPercent) / 100, decimals);
    const payerInterest = interestBearer === "customer" ? interestAmount : 0;
    const totalAmount = roundDecimals(amount + payerInterest, decimals);
    const option = {
        installments,
        installment_amount: roundDecimals(totalAmount / installments, decimals),
        total_amount: totalAmount,
        interest_amount: interestAmount,
        interest_bearer: interestAmount ? interestBearer : false,
    };
    if (
        interestPercent &&
        interestBearer === "customer" &&
        interestChargedBy === "merchant"
    ) {
        option.interest_charged_by = "merchant";
    }
    return option;
}

/**
 * The rules of the installment options, the same as `_get_options` of the
 * `payment.installment.plan` model (with the options charged by the store
 * allowed, as the Point of Sale cashier is the store). The Python code is the
 * reference: a change there needs the same change here, and the paired tests
 * (`test_installment_options.py` and the parity tour `installment_tour.esm.js`)
 * pin the same values on both sides.
 *
 * @param {Object} plan `min_installment_amount` and `line_ids`, each line with
 *      `installments`, `interest_percent`, `interest_bearer` and
 *      `interest_charged_by`.
 * @param {Number} amount The amount paid in installments, without interest.
 * @param {Number} decimals Decimal places of the currency.
 * @param {Boolean} allowSurcharge Whether the options charged by the store are
 *      offered: without a surcharge product on the configuration there is no
 *      line to carry the interest.
 * @returns {Object[]} The single payment first, then the options of the plan.
 */
export function getInstallmentOptions(plan, amount, decimals, allowSurcharge = true) {
    const minAmount = roundDecimals(plan.min_installment_amount || 0, decimals);
    const options = [buildOption(amount, decimals, 1)];
    const lines = [...plan.line_ids].sort((a, b) => a.installments - b.installments);
    for (const line of lines) {
        const option = buildOption(
            amount,
            decimals,
            line.installments,
            line.interest_percent,
            line.interest_bearer,
            line.interest_charged_by
        );
        if (option.interest_charged_by === "merchant" && !allowSurcharge) {
            continue;
        }
        if (option.installment_amount >= minAmount) {
            options.push(option);
        }
    }
    return options;
}

/**
 * The interest the store adds to the order for an option: the card issuer
 * charges the rest of the interest, and the order does not change for it.
 */
export function getSurchargeAmount(option) {
    return option && option.interest_charged_by === "merchant"
        ? option.interest_amount
        : 0;
}
