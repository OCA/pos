import {Component, useState} from "@odoo/owl";
import {Dialog} from "@web/core/dialog/dialog";
import {_t} from "@web/core/l10n/translation";

export class InstallmentPopup extends Component {
    static template = "pos_payment_installment.InstallmentPopup";
    static components = {Dialog};
    static props = {
        title: {type: String, optional: true},
        options: Array,
        installments: {type: Number, optional: true},
        getPayload: Function,
        close: Function,
    };
    static defaultProps = {
        title: _t("Card installments"),
        installments: 1,
    };

    setup() {
        this.state = useState({
            installments: this.props.installments,
            nsu: "",
            authcode: "",
            brand: "",
        });
    }

    optionLabel(option) {
        const format = this.env.utils.formatCurrency;
        const amount = format(option.installment_amount);
        if (option.installments === 1) {
            return _t("1x of %(amount)s", {amount});
        }
        if (option.interest_bearer !== "customer") {
            return _t("%(count)sx of %(amount)s, interest-free", {
                count: option.installments,
                amount,
            });
        }
        return _t("%(count)sx of %(amount)s (total %(total)s)", {
            count: option.installments,
            amount,
            total: format(option.total_amount),
        });
    }

    select(option) {
        this.state.installments = option.installments;
    }

    confirm() {
        this.props.getPayload({
            installments: this.state.installments,
            nsu: this.state.nsu.trim(),
            authcode: this.state.authcode.trim(),
            brand: this.state.brand.trim(),
        });
        this.props.close();
    }
}
