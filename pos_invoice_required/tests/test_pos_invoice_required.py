# Copyright 2026 Roberto Fichera
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html)

from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestPosInvoiceRequired(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.journal = cls.env["account.journal"].create(
            {"name": "Till Invoices", "code": "TILL", "type": "sale"}
        )
        cls.pos_config = cls.env["pos.config"].create(
            {"name": "Invoice Required", "invoice_journal_id": False}
        )

    def test_optional_by_default(self):
        self.assertEqual(self.pos_config.require_invoice, "optional")

    def test_required_needs_invoice_journal(self):
        with self.assertRaisesRegex(ValidationError, "invoice journal"):
            self.pos_config.require_invoice = "required"

    def test_invoice_journal_cannot_be_removed_when_required(self):
        self.pos_config.write(
            {"invoice_journal_id": self.journal.id, "require_invoice": "required"}
        )
        with self.assertRaisesRegex(ValidationError, "invoice journal"):
            self.pos_config.invoice_journal_id = False

    def test_setting_is_saved_from_the_settings_screen(self):
        self.env["res.config.settings"].create(
            {
                "pos_config_id": self.pos_config.id,
                "pos_invoice_journal_id": self.journal.id,
                "pos_require_invoice": "required",
            }
        )
        self.assertEqual(self.pos_config.require_invoice, "required")
        self.assertEqual(self.pos_config.invoice_journal_id, self.journal)
