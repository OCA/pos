# Copyright 2026 KMEE
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class PaymentInstallmentPlan(models.Model):
    _name = "payment.installment.plan"
    _inherit = ["payment.installment.plan", "pos.load.mixin"]

    pos_payment_method_ids = fields.Many2many(
        comodel_name="pos.payment.method",
        relation="payment_installment_plan_pos_method_rel",
        column1="plan_id",
        column2="pos_payment_method_id",
        string="PoS Payment Methods",
        help="Payments made with these Point of Sale payment methods are "
        "offered the installments of this plan. Use a method of a card terminal "
        "that is not connected to Odoo.",
    )

    def _get_pos_options(self, amount, currency, allow_surcharge=True):
        """The options the Point of Sale offers for an amount.

        The cashier is the company, so the options whose interest is charged by
        the company are offered too, if the configuration has the surcharge
        product that carries it. The Point of Sale runs the same rules in
        JavaScript (`getInstallmentOptions`) on the plan it loads.
        """
        self.ensure_one()
        return self._get_options(amount, currency, allow_surcharge=allow_surcharge)

    @api.model
    def _load_pos_data_fields(self, config_id):
        return [
            "id",
            "name",
            "sequence",
            "currency_id",
            "min_installment_amount",
            "line_ids",
            "pos_payment_method_ids",
        ]

    @api.model
    def _load_pos_data_domain(self, data):
        config = self.env["pos.config"].browse(data["pos.config"]["data"][0]["id"])
        return [
            ("active", "=", True),
            ("pos_payment_method_ids", "in", config.payment_method_ids.ids),
            ("currency_id", "=", config.currency_id.id),
            ("company_id", "in", [False, config.company_id.id]),
        ]


class PaymentInstallmentPlanLine(models.Model):
    _name = "payment.installment.plan.line"
    _inherit = ["payment.installment.plan.line", "pos.load.mixin"]

    @api.model
    def _load_pos_data_fields(self, config_id):
        return [
            "id",
            "plan_id",
            "installments",
            "interest_percent",
            "interest_bearer",
            "interest_charged_by",
        ]

    @api.model
    def _load_pos_data_domain(self, data):
        return [
            (
                "plan_id",
                "in",
                [plan["id"] for plan in data["payment.installment.plan"]["data"]],
            )
        ]
