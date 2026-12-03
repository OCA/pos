# Copyright 2026 KMEE
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class PosPayment(models.Model):
    _inherit = "pos.payment"

    installment_plan_id = fields.Many2one(
        comodel_name="payment.installment.plan",
        string="Card Installment Plan",
        copy=False,
    )
    installments = fields.Integer(string="Card Installments", default=1, copy=False)
    installment_interest_amount = fields.Monetary(
        string="Installment Interest",
        currency_field="currency_id",
        copy=False,
        help="Interest of the installments. When the card issuer charges it, "
        "the payment amount and the order are not changed. When the store "
        "charges it, the payment amount includes it and the order has a line "
        "for it.",
    )
    installment_interest_bearer = fields.Selection(
        selection=[("customer", "Customer"), ("company", "Company")],
        string="Interest Paid By",
        copy=False,
    )
    installment_interest_charged_by = fields.Selection(
        selection=[("provider", "Card Issuer"), ("merchant", "Company")],
        string="Interest Charged By",
        copy=False,
    )

    @api.model
    def _normalize_installment_values(self, vals):
        """The Point of Sale sends false for what the cashier did not set."""
        if "installments" in vals and not vals["installments"]:
            vals["installments"] = 1
        return vals

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._normalize_installment_values(vals)
        return super().create(vals_list)

    def write(self, vals):
        self._normalize_installment_values(vals)
        return super().write(vals)

    def _get_installment_base_amount(self):
        """What the payment pays of the order, without the interest the store
        charges on top."""
        self.ensure_one()
        if self.installment_interest_charged_by == "merchant":
            return self.currency_id.round(
                self.amount - self.installment_interest_amount
            )
        return self.amount

    @api.constrains(
        "installments",
        "installment_plan_id",
        "installment_interest_amount",
        "installment_interest_bearer",
        "installment_interest_charged_by",
        "amount",
    )
    def _check_installment_option(self):
        """A payment with installments can only carry an option the plan offers,
        with its interest: the client is not trusted with the rules.

        A payment made at the counter is a sale that already happened: when it
        comes from the Point of Sale (`sync_from_ui`) it is accepted and the
        difference is told on the order. Editing it in the backend is refused.
        """
        from_counter = self.env.context.get("installment_pos_sync")
        for payment in self:
            reason = payment._get_installment_divergence()
            if not reason:
                continue
            if not from_counter:
                raise ValidationError(reason)
            payment.pos_order_id.message_post(
                body=self.env._(
                    "The installments of the payment %(method)s do not match the "
                    "installment plan: %(reason)s The payment was accepted as it "
                    "was made at the counter.",
                    method=payment.payment_method_id.display_name,
                    reason=reason,
                )
            )

    def _get_installment_divergence(self):
        """Return why the installments of the payment are not what the plan
        offers, or an empty string when they are."""
        self.ensure_one()
        if self.installments <= 1:
            return ""
        plan = self.installment_plan_id
        if not plan:
            return self.env._(
                "%(count)s installments without an installment plan.",
                count=self.installments,
            )
        if self.payment_method_id not in plan.pos_payment_method_ids:
            return self.env._(
                "The plan %(plan)s is not the one of the payment method %(method)s.",
                plan=plan.display_name,
                method=self.payment_method_id.display_name,
            )
        currency = self.currency_id
        options = plan._get_pos_options(
            self._get_installment_base_amount(),
            currency,
            allow_surcharge=bool(
                self.pos_order_id.config_id.installment_surcharge_product_id
            ),
        )
        option = next(
            (o for o in options if o["installments"] == self.installments), None
        )
        if not option:
            return self.env._(
                "The plan %(plan)s does not offer %(count)s installments for this "
                "amount.",
                plan=plan.display_name,
                count=self.installments,
            )
        merchant = option.get("interest_charged_by") == "merchant"
        interest_gap = abs(option["interest_amount"] - self.installment_interest_amount)
        if (
            merchant != (self.installment_interest_charged_by == "merchant")
            or currency.compare_amounts(interest_gap, currency.rounding) > 0
        ):
            return self.env._(
                "The interest of the payment does not match the plan %(plan)s for "
                "%(count)s installments.",
                plan=plan.display_name,
                count=self.installments,
            )
        return ""

    def _get_card_brand_method(self):
        """The `payment.method` of the card brand typed at the Point of Sale."""
        self.ensure_one()
        brand = (self.card_brand or "").strip()
        if not brand:
            return self.env["payment.method"]
        return (
            self.env["payment.method"]
            .with_context(active_test=False)
            .search(
                [
                    ("is_primary", "=", False),
                    "|",
                    ("code", "=ilike", brand),
                    ("name", "=ilike", brand),
                ],
                limit=1,
            )
        )

    def _get_account_payment_installment_values(self):
        """The values of the accounting payment that come from the card data
        and the installments of this payment."""
        self.ensure_one()
        values = {}
        if self.installments > 1:
            values.update(
                {
                    "installments": self.installments,
                    "installment_interest_amount": self.installment_interest_amount,
                    "installment_interest_bearer": self.installment_interest_bearer,
                    "installment_interest_charged_by": (
                        self.installment_interest_charged_by
                    ),
                }
            )
        brand = self._get_card_brand_method()
        if brand:
            values["card_brand_id"] = brand.id
        if self.payment_ref_no:
            values["acquirer_reference"] = self.payment_ref_no
        if self.payment_method_authcode:
            values["authorization_code"] = self.payment_method_authcode
        return values
