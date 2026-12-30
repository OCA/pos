/** Copyright 2026 La Casa del Carpintero
 *  License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html). */
import {AlertDialog} from "@web/core/confirmation_dialog/confirmation_dialog";
import {OpeningControlPopup} from "@point_of_sale/app/components/popups/opening_control_popup/opening_control_popup";
import {PosStore} from "@point_of_sale/app/services/pos_store";
import {RateOfTheDayPopup} from "./rate_of_the_day_popup.esm";
import {_t} from "@web/core/l10n/translation";
import {makeAwaitable} from "@point_of_sale/app/utils/make_awaitable_dialog";
import {patch} from "@web/core/utils/patch";

const MODEL = "res.currency.rate.confirmation";

patch(PosStore.prototype, {
    async afterProcessServerData() {
        const result = await super.afterProcessServerData(...arguments);
        // A session opened earlier: ask now. A new one asks once it is opened.
        if (this.session.state === "opened") {
            this.checkRatesOfTheDay();
        }
        return result;
    },

    /**
     * Asks for the exchange rate of the day of each foreign currency of the
     * point of sale that is still to decide, and uses the decided one.
     */
    async checkRatesOfTheDay() {
        let rates = [];
        try {
            rates = await this.data.call(MODEL, "pos_rates_of_the_day", [
                this.config.id,
            ]);
        } catch {
            // Offline or not allowed: the point of sale keeps the rate it has.
            return;
        }
        for (const rate of rates.filter((r) => r.state === "pending")) {
            await this.askRateOfTheDay(rate);
        }
    },

    async askRateOfTheDay(rate) {
        const payload = await makeAwaitable(this.dialog, RateOfTheDayPopup, {rate});
        if (!payload) {
            return;
        }
        try {
            const decided = await this.data.call(MODEL, "pos_confirm_rate_of_the_day", [
                this.config.id,
                rate.currency_id,
                payload.rate,
            ]);
            this.setCurrencyRate(decided.currency_id, decided.rate);
        } catch (error) {
            const message = error?.data?.message || error?.message || String(error);
            await makeAwaitable(this.dialog, AlertDialog, {
                title: _t("The exchange rate was not saved"),
                body: message,
            });
            // Another point of sale may have decided it meanwhile.
            let fresh = null;
            try {
                fresh = (
                    await this.data.call(MODEL, "pos_rates_of_the_day", [
                        this.config.id,
                    ])
                ).find((r) => r.currency_id === rate.currency_id);
            } catch {
                return;
            }
            if (fresh?.state === "pending") {
                await this.askRateOfTheDay(fresh);
            } else if (fresh) {
                this.setCurrencyRate(fresh.currency_id, fresh.pos_rate);
            }
        }
    },

    setCurrencyRate(currencyId, rate) {
        const currency = this.models["res.currency"].get(currencyId);
        if (currency && rate) {
            currency.rate = rate;
        }
    },
});

patch(OpeningControlPopup.prototype, {
    async confirm() {
        await super.confirm(...arguments);
        if (this.pos.session.state === "opened") {
            this.pos.checkRatesOfTheDay();
        }
    },
});
