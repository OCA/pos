# Copyright 2026 BINHEX Systems Solutions S.L. (https://www.binhex.es)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class PosConfig(models.Model):
    _inherit = "pos.config"

    sale_settle_update_order = fields.Boolean(
        string="Update Sale Order With Charged Quantities",
        help="When settling a sale order, link the products added to the order "
        "to the sale order lines and, once the order is paid, update the sale "
        "order with the quantities charged in the Point of Sale.",
    )
    sale_settle_allow_partial = fields.Boolean(
        string="Allow Partial Pickup",
        help="Allow the cashier to mark a settlement as a partial pickup, which "
        "never reduces the quantities still pending on the sale order.",
    )
    sale_settle_ask_differences = fields.Boolean(
        string="Ask What To Do With Differences",
        help="Before the payment, when the charged quantities, prices or "
        "discounts differ from the sale order, let the cashier choose between "
        "updating the sale order (prices and discounts included) and selling "
        "everything in the Point of Sale while cancelling the sale order. "
        "Otherwise only the quantities are updated and the lines must keep "
        "the price and discount of the sale order.",
    )
    sale_settle_double_charge_warning = fields.Boolean(
        string="Warn About Possible Double Charge",
        default=True,
        help="Before the payment, warn the cashier when the order keeps the "
        "lines loaded from the sale order together with new lines linked to "
        "the same sale order lines.",
    )
