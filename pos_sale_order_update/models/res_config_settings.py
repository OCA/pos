# Copyright 2026 BINHEX Systems Solutions S.L. (https://www.binhex.es)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    pos_sale_settle_update_order = fields.Boolean(
        related="pos_config_id.sale_settle_update_order",
        readonly=False,
    )
    pos_sale_settle_allow_partial = fields.Boolean(
        related="pos_config_id.sale_settle_allow_partial",
        readonly=False,
    )
    pos_sale_settle_ask_differences = fields.Boolean(
        related="pos_config_id.sale_settle_ask_differences",
        readonly=False,
    )
    pos_sale_settle_double_charge_warning = fields.Boolean(
        related="pos_config_id.sale_settle_double_charge_warning",
        readonly=False,
    )
