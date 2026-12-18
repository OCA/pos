# Copyright (C) 2016-Today: La Louve (<http://www.lalouve.net/>)
# @author: Sylvain LE GAL (https://twitter.com/legalsylvain)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import models


class ResUsers(models.Model):
    _inherit = "res.users"

    def _load_pos_data(self, data):
        """Expose the extra access-right groups the current user belongs to.

        In Odoo 16.0 this was done by overriding
        ``pos.session._get_pos_ui_res_users``. That method no longer exists:
        since Odoo 17.0 the Point of Sale frontend loads its data through the
        ``_load_pos_data`` mechanism, so we enrich the ``res.users`` payload
        here instead.
        """
        result = super()._load_pos_data(data)
        config = self.env["pos.config"].browse(data["pos.config"]["data"][0]["id"])
        user = self.browse(result["data"][0]["id"])
        groups = user.groups_id
        result["data"][0].update(
            {
                "hasGroupPayment": config.group_payment_id in groups,
                "hasGroupDiscount": config.group_discount_id in groups,
                "hasGroupNegativeQty": config.group_negative_qty_id in groups,
                "hasGroupPriceControl": config.group_change_unit_price_id in groups,
                "hasGroupMultiOrder": config.group_multi_order_id in groups,
                "hasGroupDeleteOrder": config.group_delete_order_id in groups,
                "hasGroupDeleteOrderLine": config.group_delete_order_line_id in groups,
            }
        )
        return result
