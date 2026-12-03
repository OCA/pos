# © 2015 ACSONE SA/NV (<http://acsone.eu>)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class WizardPosMoveReason(models.TransientModel):
    _name = "wizard.pos.move.reason"
    _description = "PoS Move Reasons Wizard"

    def _default_move_type(self):
        return self.env.context.get("default_move_type", "out")

    def _default_session_id(self):
        return self.env.context.get("active_id", False)

    _MOVE_TYPE_SELECTION = [
        ("in", "Put Money In"),
        ("out", "Take Money Out"),
    ]

    move_type = fields.Selection(
        selection=_MOVE_TYPE_SELECTION, default=_default_move_type, required=True
    )

    move_reason_id = fields.Many2one(
        comodel_name="pos.move.reason", string="Move Reason", required=True
    )

    journal_id = fields.Many2one(
        comodel_name="account.journal",
        string="Journal",
        domain="[('id', 'in', journal_ids)]",
        required=True,
    )

    session_id = fields.Many2one(
        comodel_name="pos.session",
        string="Current Session",
        default=_default_session_id,
        required=True,
        readonly=True,
    )

    journal_ids = fields.Many2many(
        comodel_name="account.journal", related="move_reason_id.journal_ids"
    )

    name = fields.Char(string="Reason")

    amount = fields.Float(required=True)

    @api.onchange("move_type")
    def onchange_move_type(self):
        if self.move_type == "in":
            return {"domain": {"move_reason_id": [("income_account_id", "!=", False)]}}
        else:
            return {"domain": {"move_reason_id": [("expense_account_id", "!=", False)]}}

    @api.onchange("move_reason_id")
    def onchange_reason(self):
        if len(self.journal_ids) == 1:
            self.journal_id = fields.first(self.journal_ids).id

    @api.constrains("amount")
    def _check_amount(self):
        if any(w.amount <= 0 for w in self):
            raise UserError(_("Invalid Amount"))

    def apply(self):
        self.ensure_one()
        extras = {
            "translatedType": {"in": _("in"), "out": _("out")}.get(self.move_type),
            "formattedAmount": self.session_id.currency_id.format(self.amount),
            "move_reason_id": self.move_reason_id.id,
            "journal_id": self.journal_id.id,
        }
        self.session_id.try_cash_in_out(
            self.move_type, self.amount, self.name or "", extras
        )
