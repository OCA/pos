# Copyright 2025 Binhex - Adasat Torres de León
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
from odoo import models


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    def _load_pos_data(self, data):
        """Expose the extra access-right groups of each cashier (employee).

        In Odoo 16.0 this was done by overriding
        ``pos.session._get_pos_ui_hr_employee``. That method no longer exists:
        since Odoo 17.0 the employees are loaded through ``_load_pos_data``,
        so we enrich the payload here. The rights are read from the employee's
        related user; if the employee has no user, they fall back to the
        current user, as in the original module.
        """
        result = super()._load_pos_data(data)
        config = self.env["pos.config"].browse(data["pos.config"]["data"][0]["id"])
        for employee in result["data"]:
            user_id = employee.get("user_id") or self.env.user.id
            user = self.env["res.users"].browse(user_id)
            groups = user.groups_id
            employee.update(
                hasGroupPayment=config.group_payment_id in groups,
                hasGroupDiscount=config.group_discount_id in groups,
                hasGroupNegativeQty=config.group_negative_qty_id in groups,
                hasGroupPriceControl=config.group_change_unit_price_id in groups,
                hasGroupMultiOrder=config.group_multi_order_id in groups,
                hasGroupDeleteOrder=config.group_delete_order_id in groups,
                hasGroupDeleteOrderLine=config.group_delete_order_line_id in groups,
            )
        return result
