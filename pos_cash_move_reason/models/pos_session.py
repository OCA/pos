# Copyright (C) 2019-Today: GTRAP (<http://www.grap.coop/>)
# @author: Sylvain LE GAL (https://twitter.com/legalsylvain)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import _, api, fields, models
from odoo.exceptions import AccessError


class PosSession(models.Model):
    _inherit = "pos.session"

    display_move_reason_income = fields.Boolean(compute="_compute_display_move_reason")

    display_move_reason_expense = fields.Boolean(compute="_compute_display_move_reason")

    def _compute_display_move_reason(self):
        MoveReason = self.env["pos.move.reason"]
        all_reasons = MoveReason.search(
            [("company_id", "in", self.mapped("config_id.company_id").ids)]
        )
        for session in self:
            # Get all reasons
            reasons = all_reasons.filtered_domain(
                [("company_id", "=", session.config_id.company_id.id)]
            )
            session.display_move_reason_income = len(
                reasons.filtered(lambda x: x.income_account_id)
            )
            session.display_move_reason_expense = len(
                reasons.filtered(lambda x: x.expense_account_id)
            )

    def button_move_income(self):
        return self._button_move_reason("in")

    def button_move_expense(self):
        return self._button_move_reason("out")

    def _button_move_reason(self, move_type):
        action = (
            self.env.ref("pos_cash_move_reason.action_wizard_pos_move_reason")
            .sudo()
            .read()[0]
        )
        action["context"] = {"default_move_type": move_type}
        return action

    # ##################
    # Loader Section
    # ##################
    def _pos_ui_models_to_load(self):
        result = super()._pos_ui_models_to_load()
        result.append("pos.move.reason")
        result.append("account.journal")
        return result

    def _get_pos_ui_pos_move_reason(self, params):
        return self.env["pos.move.reason"].search_read(**params["search_params"])

    def _loader_params_pos_move_reason(self):
        return {
            "search_params": {
                "fields": [
                    "name",
                    "journal_ids",
                    "income_account_id",
                    "expense_account_id",
                ],
            },
        }

    def _get_pos_ui_account_journal(self, params):
        return self.env["account.journal"].search_read(**params["search_params"])

    def _loader_params_account_journal(self):
        return {"search_params": {"fields": ["name"]}}

    def _loader_params_pos_payment_method(self):
        result = super()._loader_params_pos_payment_method()
        result["search_params"]["fields"].append("journal_id")
        return result

    # ########################
    # Overload Section
    # ########################
    def try_cash_in_out(self, _type, amount, reason, extras):
        move_reason = self.env["pos.move.reason"].browse(extras["move_reason_id"])
        journal = self.env["account.journal"].browse(extras["journal_id"])
        if _type == "in":
            counterpart_account = move_reason.income_account_id
            move_name = _("Cash In")
        else:
            counterpart_account = move_reason.expense_account_id
            move_name = _("Cash Out")

        # Fix odoo core thta doesn't translate the body
        body = _(
            "%(move_name)s<br />"
            "- Amount: %(amount)s <br />"
            "- Journal: %(journal_name)s <br />"
            "- Reason: %(description)s",
            move_name=move_name,
            amount=extras["formattedAmount"],
            journal_name=journal.name,
            description=move_reason.name + (reason and f" - {reason}" or ""),
        )

        return super(
            PosSession,
            self.with_context(
                context_try_cash_in_out={
                    "counterpart_account_id": counterpart_account.id,
                    "pos_move_reason_id": move_reason.id,
                    "journal_id": journal.id,
                    "body": body,
                }
            ),
        ).try_cash_in_out(_type, amount, reason, extras)

    @api.returns("mail.message", lambda value: value.id)
    def message_post(self, body="", *args, **kwargs):
        extra_context = self.env.context.get("context_try_cash_in_out")
        if extra_context:
            body = extra_context.get("body")
        return super().message_post(body=body, *args, **kwargs)

    # ########################
    # Overwrite Section
    # ########################
    def get_closing_control_data(self):

        if not self.env.user.has_group("point_of_sale.group_pos_user"):
            raise AccessError(
                _(
                    "You don't have the access rights to get the "
                    "point of sale closing control data."
                )
            )
        self.ensure_one()

        # -------------------------
        # FROM CORE CODE
        # -------------------------
        orders = self.order_ids.filtered(
            lambda o: o.state == "paid" or o.state == "invoiced"
        )
        payments = orders.payment_ids.filtered(
            lambda p: p.payment_method_id.type != "pay_later"
        )
        pay_later_payments = orders.payment_ids - payments
        cash_payment_method_ids = self.payment_method_ids.filtered(
            lambda pm: pm.type == "cash"
        )
        default_cash_payment_method_id = (
            cash_payment_method_ids[0] if cash_payment_method_ids else None
        )
        total_default_cash_payment_amount = (
            sum(
                payments.filtered(
                    lambda p: p.payment_method_id == default_cash_payment_method_id
                ).mapped("amount")
            )
            if default_cash_payment_method_id
            else 0
        )
        cash_in_out_list = []
        last_session = self.search(
            [("config_id", "=", self.config_id.id), ("id", "!=", self.id)], limit=1
        )

        # New
        other_payment_methods_data = []
        all_account_bank_statement_lines = self.sudo().statement_line_ids

        # -------------------------------------
        # LOOP PAYMENTS OF EACH PAYMENT METHODS
        # -------------------------------------
        for pm in self.payment_method_ids:

            pm_payments = payments.filtered(lambda p: p.payment_method_id == pm)
            payment_amount = sum(pm_payments.mapped("amount"))
            payment_count = len(pm_payments)

            # --------------------------
            # TOTAL : PAYMENT + IN / OUT
            # --------------------------
            total_amount = payment_amount

            # Init
            move_list = []
            move_in_count = 0
            move_out_count = 0

            statement_lines = all_account_bank_statement_lines.filtered(
                lambda l: l.journal_id == pm.journal_id
            )

            for move in statement_lines.sorted("create_date"):
                if move.amount > 0:
                    move_in_count += 1
                    name = f"Cash in {move_in_count}"
                else:
                    move_out_count += 1
                    name = f"Cash out {move_out_count}"

                # TOTAL : PAYMENT + IN / OUT
                total_amount += move.amount
                move_list.append(
                    {
                        "name": move.payment_ref if move.payment_ref else name,
                        "amount": move.amount,
                    }
                )

            # -------------------------------------------
            # CASH SPECIFIC DATA to fit Odoo res needed
            # -------------------------------------------
            if pm.id == default_cash_payment_method_id.id:
                cash_in_out_list = move_list
                continue
            else:

                # -------------------------
                # BUILD RESULT
                # -------------------------
                other_payment_methods_data.append(
                    {
                        "name": pm.name,
                        "amount": total_amount,
                        "number": payment_count,
                        "id": pm.id,
                        "type": pm.type,
                        "payments": {
                            "amount": payment_amount,
                            "count": payment_count,
                        },
                        "moves": move_list,
                    }
                )

        # -------------------------
        # FINAL RETURN
        # -------------------------
        return {
            "orders_details": {
                "quantity": len(orders),
                "amount": sum(orders.mapped("amount_total")),
            },
            "payments_amount": sum(payments.mapped("amount")),
            "pay_later_amount": sum(pay_later_payments.mapped("amount")),
            "opening_notes": self.opening_notes,
            # default_cash_details → add filtered for amount
            "default_cash_details": {
                "name": default_cash_payment_method_id.name,
                "amount": last_session.cash_register_balance_end_real
                + total_default_cash_payment_amount
                + sum(
                    self.sudo()
                    .statement_line_ids.filtered(
                        lambda l: l.journal_id
                        == default_cash_payment_method_id.journal_id
                    )
                    .mapped("amount")
                ),
                "opening": last_session.cash_register_balance_end_real,
                "payment_amount": total_default_cash_payment_amount,
                "moves": cash_in_out_list,
                "id": default_cash_payment_method_id.id,
            }
            if default_cash_payment_method_id
            else None,
            "other_payment_methods": other_payment_methods_data,
            "is_manager": self.user_has_groups("point_of_sale.group_pos_manager"),
            "amount_authorized_diff": self.config_id.amount_authorized_diff
            if self.config_id.set_maximum_difference
            else None,
        }
