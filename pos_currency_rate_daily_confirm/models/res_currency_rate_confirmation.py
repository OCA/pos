# Copyright 2026 La Casa del Carpintero
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import api, fields, models
from odoo.exceptions import UserError

# An own rate further than this from the suggested one is a typo (1.9 for 19).
POS_MAX_DEVIATION = 0.25


class ResCurrencyRateConfirmation(models.Model):
    _inherit = "res.currency.rate.confirmation"

    @api.model
    def _pos_config(self, config_id):
        config = self.env["pos.config"].browse(config_id).exists()
        if not config:
            raise UserError(self.env._("The point of sale does not exist."))
        config.check_access("read")
        return config

    @api.model
    def _pos_currencies(self, config):
        """The foreign currencies the point of sale takes payments in."""
        return config.payment_method_ids.currency_ids - (
            config.currency_id | config.company_id.currency_id
        )

    @api.model
    def _pos_rate(self, config, currency):
        """The rate of ``currency`` as the point of sale loads it."""
        company = config.company_id
        return self.env["res.currency"]._get_conversion_rate(
            company.currency_id, currency, company, fields.Date.context_today(self)
        )

    @api.model
    def pos_rates_of_the_day(self, config_id):
        """The rates of today of the currencies of the point of sale."""
        config = self._pos_config(config_id)
        today = fields.Date.context_today(self)
        result = []
        for currency in self._pos_currencies(config):
            confirmation = self._get_for(config.company_id, currency, today)
            result.append(
                {
                    "currency_id": currency.id,
                    "currency_name": currency.name,
                    "company_currency_name": confirmation.company_currency_id.name,
                    "date": fields.Date.to_string(today),
                    "state": confirmation.state,
                    "suggested_rate": confirmation._suggested_rate(),
                    "provider_rate": confirmation.provider_rate,
                    "provider_name": confirmation.provider_id.name or "",
                    "rate": confirmation.rate,
                    "pos_rate": self._pos_rate(config, currency),
                }
            )
        return result

    @api.model
    def pos_confirm_rate_of_the_day(self, config_id, currency_id, rate=False):
        """Decide today's rate from the point of sale.

        Whoever operates the point of sale may decide it while it is still to
        decide. ``rate`` is units of the company currency per unit of the
        currency; by default, the suggested one.
        """
        config = self._pos_config(config_id)
        currency = self.env["res.currency"].browse(currency_id)
        if currency not in self._pos_currencies(config):
            raise UserError(
                self.env._("The point of sale takes no payments in %s.", currency.name)
            )
        confirmation = self._get_for(
            config.company_id, currency, fields.Date.context_today(self)
        )
        if confirmation.state == "confirmed":
            raise UserError(
                self.env._(
                    "The exchange rate of today is already decided: %s. It can "
                    "only be changed in the backend.",
                    confirmation.rate,
                )
            )
        suggested = confirmation._suggested_rate()
        if rate and abs(rate - suggested) > suggested * POS_MAX_DEVIATION:
            raise UserError(
                self.env._(
                    "%(rate)s is too far from the suggested rate, %(suggested)s. "
                    "Check it.",
                    rate=rate,
                    suggested=round(suggested, 4),
                )
            )
        confirmation._confirm_rate(rate or None, origin="pos", check=False)
        return {"currency_id": currency.id, "rate": self._pos_rate(config, currency)}
