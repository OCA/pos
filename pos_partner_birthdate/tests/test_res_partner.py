# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo.tests.common import TransactionCase


class TestResPartnerPOSBirthdate(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create(
            {
                "name": "Test Partner",
            }
        )
        cls.config = cls.env["pos.config"].create({"name": "Test POS"})

    def test_load_pos_data_fields_includes_birthdate(self):
        fields = self.partner._load_pos_data_fields(self.config.id)
        self.assertIn("birthdate_date", fields)
        self.assertEqual(fields.count("birthdate_date"), 1)

    def test_pos_partner_form_includes_birthdate(self):
        view = self.env["res.partner"].get_view(
            view_id=self.env.ref("point_of_sale.view_partner_form_pos_ui").id,
            view_type="form",
        )
        self.assertIn('name="birthdate_date"', view["arch"])
