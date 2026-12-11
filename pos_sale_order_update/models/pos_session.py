# Copyright 2026 BINHEX Systems Solutions S.L. (https://www.binhex.es)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models


class PosSession(models.Model):
    _inherit = "pos.session"

    def _get_pos_ui_res_users(self, params):
        user = super()._get_pos_ui_res_users(params)
        user["sale_settle_can_cancel"] = self.env.user.has_group(
            "pos_sale_order_update.pos_order_group_sale_settle_cancel"
        )
        return user
