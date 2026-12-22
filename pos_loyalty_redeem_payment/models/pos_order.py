from collections import defaultdict

from odoo import api, models


class PosOrder(models.Model):
    _inherit = "pos.order"

    def _process_saved_order(self, draft):
        order_id = super()._process_saved_order(draft)
        # Draft orders can be synced several times from the PoS: only redeem
        # the gift cards once the order is paid.
        if not draft and self.state in ("paid", "done", "invoiced"):
            self._apply_redeem_amount()
        return order_id

    def _apply_redeem_amount(self):
        """Subtract the amounts paid with gift cards from their points.

        A loyalty history line is created for each payment. It is linked to
        the pos.payment and not to the pos.order: pos_loyalty skips the coupon
        data of a program that already has a history line on the order (see
        ``_remove_duplicate_coupon_data``), which would prevent a gift card of
        the same program sold in this order from being created. The history
        line also ensures that a payment is never redeemed twice.
        """
        self.ensure_one()
        payments = self.payment_ids.filtered(
            lambda p: p.coupon_id and p.currency_id.compare_amounts(p.amount, 0) > 0
        )
        if not payments:
            return
        History = self.env["loyalty.history"]
        redeemed_payment_ids = set(
            History.search(
                [
                    ("order_model", "=", payments._name),
                    ("order_id", "in", payments.ids),
                ]
            ).mapped("order_id")
        )
        history_vals_list = []
        for payment in payments:
            if payment.id in redeemed_payment_ids:
                continue
            payment.coupon_id.points -= payment.amount
            history_vals_list.append(
                {
                    "card_id": payment.coupon_id.id,
                    "order_model": payment._name,
                    "order_id": payment.id,
                    "description": self.env._("Onsite %s", self.display_name),
                    "used": payment.amount,
                    "issued": 0.0,
                }
            )
        History.create(history_vals_list)

    @api.model
    def get_loy_card_reports_from_order(self, order_ids):
        coupons = self.browse(order_ids).payment_ids.coupon_id
        if not coupons:
            return False
        report_per_program = {}
        coupon_per_report = defaultdict(list)
        for coupon in coupons:
            trigger = "create"
            if coupon.currency_id.is_zero(coupon.points):
                trigger = "points_reach"
            if (
                coupon.program_id not in report_per_program
                or not report_per_program[coupon.program_id]
            ):
                report_per_program[coupon.program_id] = (
                    coupon.program_id.communication_plan_ids.filtered(
                        lambda c, trig=trigger: c.trigger == trig
                    ).pos_report_print_id
                )
            for report in report_per_program[coupon.program_id]:
                coupon_per_report[report.id].append(coupon.id)
        return {"coupon_report": coupon_per_report}
