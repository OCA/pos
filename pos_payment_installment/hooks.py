# Copyright 2026 KMEE
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).


def post_init_hook(env):
    """Give the surcharge product to the configurations that already exist: the
    default of the field only reaches the ones created afterwards, and without
    the product the options charged by the store are not offered."""
    product = env.ref(
        "account_payment_installment.product_installment_surcharge",
        raise_if_not_found=False,
    )
    if product:
        env["pos.config"].with_context(active_test=False).search(
            [("installment_surcharge_product_id", "=", False)]
        ).installment_surcharge_product_id = product
