# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.tests import Form, TransactionCase


class TestResPartner(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.view = cls.env.ref("point_of_sale.view_partner_form_pos_ui")
        cls.config = cls.env["pos.config"].create({"name": "Test POS"})

    def _set_names_order(self, order):
        self.env["ir.config_parameter"].sudo().set_str("partner_names_order", order)

    def _create_partner_from_pos_form(self):
        with Form(self.env["res.partner"], view=self.view) as form:
            form.lastname = "Doe"
            form.firstname = "Jane"
        return form.record

    def test_load_pos_data_fields(self):
        fields = self.env["res.partner"]._load_pos_data_fields(self.config)
        self.assertIn("firstname", fields)
        self.assertIn("lastname", fields)

    def test_create_first_last(self):
        self._set_names_order("first_last")
        partner = self._create_partner_from_pos_form()
        self.assertEqual(partner.name, "Jane Doe")

    def test_create_last_first_comma(self):
        self._set_names_order("last_first_comma")
        partner = self._create_partner_from_pos_form()
        self.assertEqual(partner.name, "Doe, Jane")

    def test_edit_company_name(self):
        partner = self.env["res.partner"].create(
            {
                "name": "Test Company",
                "country_id": self.env.ref("base.be").id,
                "vat": "BE0477472701",
            }
        )
        self.assertTrue(partner.is_company)
        with Form(partner, view=self.view) as form:
            form.name = "Renamed Company"
        self.assertEqual(partner.name, "Renamed Company")
        self.assertEqual(partner.lastname, "Renamed Company")
        self.assertFalse(partner.firstname)
