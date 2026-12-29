/** Copyright 2026 La Casa del Carpintero
 *  License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html). */
import {Component, proxy, t, useProps} from "@odoo/owl";
import {Dialog} from "@web/core/dialog/dialog";
import {_t} from "@web/core/l10n/translation";

/**
 * Asks the cashier for the exchange rate of the day: the suggested one, their
 * own, or nothing (cancel). The payload is ``{ rate }``, ``rate`` false for
 * the suggested one.
 */
export class RateOfTheDayPopup extends Component {
    static template = "pos_currency_rate_daily_confirm.RateOfTheDayPopup";
    static components = {Dialog};
    props = useProps({
        rate: t.object(),
        getPayload: t.function(),
        close: t.function(),
    });

    setup() {
        this.state = proxy({
            own: Number(this.props.rate.suggested_rate).toFixed(4),
            error: "",
        });
    }

    get title() {
        return _t("Exchange rate of %(currency)s today", {
            currency: this.props.rate.currency_name,
        });
    }

    formatRate(value) {
        return Number(value).toFixed(4);
    }

    acceptSuggested() {
        this.props.getPayload({rate: false});
        this.props.close();
    }

    useOwn() {
        const value = parseFloat(String(this.state.own).replace(",", "."));
        if (!(value > 0)) {
            this.state.error = _t("Type an exchange rate greater than zero.");
            return;
        }
        this.props.getPayload({rate: value});
        this.props.close();
    }

    cancel() {
        this.props.close();
    }
}
