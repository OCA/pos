# Copyright 2026 KMEE
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import fields, models


class PosConfig(models.Model):
    _inherit = "pos.config"

    installment_surcharge_product_id = fields.Many2one(
        comodel_name="product.product",
        string="Installment Surcharge Product",
        domain="[('type', '=', 'service')]",
        default=lambda self: self.env.ref(
            "account_payment_installment.product_installment_surcharge",
            raise_if_not_found=False,
        ),
        help="Product of the line added to the order for the interest the store "
        "charges on an installment payment, as the tip product does for tips. "
        "Its income account receives the interest. Leave empty to charge no "
        "interest at the Point of Sale.",
    )

    def _get_special_products(self):
        """The surcharge product of every configuration (the method is called on
        an empty recordset), as `pos_discount` does with the discount product."""
        res = super()._get_special_products()
        default_product = (
            self.env.ref(
                "account_payment_installment.product_installment_surcharge",
                raise_if_not_found=False,
            )
            or self.env["product.product"]
        )
        return (
            res
            | self.env["pos.config"]
            .search([])
            .mapped("installment_surcharge_product_id")
            | default_product
        )
