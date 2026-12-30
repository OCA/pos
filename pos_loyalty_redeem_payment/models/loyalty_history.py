from odoo import models


class LoyaltyHistory(models.Model):
    _inherit = "loyalty.history"

    def _get_order_description(self):
        # History lines of redeem payments are linked to the payment,
        # display the related PoS order instead.
        if self.order_model == "pos.payment":
            payment = self.env["pos.payment"].browse(self.order_id)
            return payment.pos_order_id.display_name
        return super()._get_order_description()
