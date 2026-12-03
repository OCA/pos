# Copyright 2026 KMEE
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, models


class PosSession(models.Model):
    _inherit = "pos.session"

    @api.model
    def _load_pos_data_models(self, config_id):
        models_to_load = super()._load_pos_data_models(config_id)
        # The plan goes first: the options are loaded for the plans found.
        return models_to_load + [
            "payment.installment.plan",
            "payment.installment.plan.line",
        ]

    def _get_split_account_payment_vals(
        self, payment, amounts, accounting_partner, destination_account
    ):
        """The accounting payment of a payment method that splits the
        transactions keeps the installments and the card data of the Point of
        Sale payment."""
        values = super()._get_split_account_payment_vals(
            payment, amounts, accounting_partner, destination_account
        )
        values.update(payment._get_account_payment_installment_values())
        return values
