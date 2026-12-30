# Copyright (C) 2023-Today Level Prime Srl (<http://www.levelprime.com>)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class PosConfig(models.Model):
    _inherit = "pos.config"

    require_invoice = fields.Selection(
        [("no", "No Invoice"), ("optional", "Optional"), ("required", "Required")],
        default="optional",
    )

    @api.constrains("require_invoice", "invoice_journal_id")
    def _check_require_invoice(self):
        for config in self:
            if config.require_invoice == "required" and not config.invoice_journal_id:
                raise ValidationError(
                    self.env._(
                        "Set an invoice journal on the point of sale %s "
                        "to require the invoice.",
                        config.name,
                    )
                )
