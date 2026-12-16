# Copyright 2026 KMEE
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, models


class PosOrder(models.Model):
    _inherit = "pos.order"

    @api.model
    def sync_from_ui(self, orders):
        """An order made at the counter is a sale that happened: if its
        installments do not match the plan as it is now (the plan was changed
        after the sale, the Point of Sale was offline), the order is accepted
        and the difference is told on it."""
        return super(
            PosOrder, self.with_context(installment_pos_sync=True)
        ).sync_from_ui(orders)
