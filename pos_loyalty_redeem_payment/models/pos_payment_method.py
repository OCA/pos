from odoo import api, fields, models


class PosPaymentMethod(models.Model):
    _inherit = "pos.payment.method"

    used_for_loyalty_program = fields.Boolean(
        string="Used for loyalty program",
        help="In PoS interface, this method allows to redeem a gift card.",
    )
    program_id = fields.Many2one("loyalty.program")

    @api.model
    def _load_pos_data_fields(self, config_id):
        fields = super()._load_pos_data_fields(config_id)
        fields.append("used_for_loyalty_program")
        return fields
