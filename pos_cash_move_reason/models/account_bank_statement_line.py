# Copyright (C) 2026-Today: GTRAP (<https://www.grap.coop/>)
# @author: Quentin DUPONT
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import api, fields, models


class AccountBankStatementLine(models.Model):
    _inherit = "account.bank.statement.line"

    pos_move_reason_id = fields.Many2one(comodel_name="pos.move.reason")

    @api.model_create_multi
    def create(self, vals_list):
        extra_context = self.env.context.get("context_try_cash_in_out")
        if extra_context:
            for vals in vals_list:
                vals.update(
                    {
                        "journal_id": extra_context["journal_id"],
                        "pos_move_reason_id": extra_context["pos_move_reason_id"],
                        "counterpart_account_id": extra_context[
                            "counterpart_account_id"
                        ],
                    }
                )
        return super().create(vals_list)
