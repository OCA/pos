# Copyright 2026 BINHEX Systems Solutions S.L. (https://www.binhex.es)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import SUPERUSER_ID, Command, api, fields, registry
from odoo.tests.common import get_db_name

from odoo.addons.point_of_sale.tests.test_frontend import TestPointOfSaleHttpCommon


class PosSaleOrderUpdateCommon(TestPointOfSaleHttpCommon):
    @classmethod
    def setUpClass(cls, chart_template_ref=None):
        super().setUpClass(
            chart_template_ref=chart_template_ref or cls._get_chart_template_ref()
        )
        # Weighing scales work with grams.
        cls.env.ref("product.decimal_product_uom").digits = 3
        cls.uom_kg = cls.env.ref("uom.product_uom_kgm")
        cls.uom_kg.rounding = 0.001
        cls.uom_gram = cls.env.ref("uom.product_uom_gram")
        cls.partner = cls.env["res.partner"].create({"name": "Settlement Customer"})
        cls.other_partner = cls.env["res.partner"].create({"name": "Other Customer"})
        cls.product_kg = cls.env["product.product"].create(
            {
                "name": "Pork Loin",
                "type": "product",
                "available_in_pos": True,
                "uom_id": cls.uom_kg.id,
                "uom_po_id": cls.uom_kg.id,
                "lst_price": 10.0,
                "taxes_id": [Command.clear()],
                "barcode": "2100006000009",
            }
        )
        cls.product_unit = cls.env["product.product"].create(
            {
                "name": "Sausage Pack",
                "type": "product",
                "available_in_pos": True,
                "lst_price": 5.0,
                "taxes_id": [Command.clear()],
            }
        )
        cls.down_payment_product = cls.env["product.product"].create(
            {
                "name": "Down Payment (PoS)",
                "type": "service",
                "available_in_pos": True,
                "taxes_id": [Command.clear()],
            }
        )
        cls.main_pos_config.write(
            {
                "sale_settle_update_order": True,
                "down_payment_product_id": cls.down_payment_product.id,
            }
        )
        cls.uid_sequence = 0

    @classmethod
    def _get_chart_template_ref(cls):
        """Chart of accounts of the test companies.

        AccountTestInvoicingCommon skips the tests when the generic chart is
        not installed, which happens when the database has another
        localization (e.g. l10n_fr, required by another addon of the
        repository): use an installed chart then.
        """
        with registry(get_db_name()).cursor() as cr:
            env = api.Environment(cr, SUPERUSER_ID, {})
            if env.ref(
                "l10n_generic_coa.configurable_chart_template", raise_if_not_found=False
            ):
                return None
            template = env["account.chart.template"].search([], limit=1)
            return template and template.get_external_id()[template.id] or None

    @classmethod
    def setup_company_data(cls, company_name, chart_template=None, **kwargs):
        # Localized charts may require the country of the company to open a
        # Point of Sale session (e.g. l10n_fr_pos_cert).
        chart_template = chart_template or cls.env.company.chart_template_id
        if chart_template.country_id and "country_id" not in kwargs:
            kwargs["country_id"] = chart_template.country_id.id
        return super().setup_company_data(
            company_name, chart_template=chart_template, **kwargs
        )

    def _create_sale_order(self, lines, confirm=True, partner=None):
        """:param lines: list of (product, quantity, price[, uom])"""
        order_lines = []
        for values in lines:
            product, qty, price = values[:3]
            uom = values[3] if len(values) > 3 else product.uom_id
            order_lines.append(
                Command.create(
                    {
                        "product_id": product.id,
                        "product_uom_qty": qty,
                        "product_uom": uom.id,
                        "price_unit": price,
                        "tax_id": [Command.clear()],
                    }
                )
            )
        sale_order = self.env["sale.order"].create(
            {"partner_id": (partner or self.partner).id, "order_line": order_lines}
        )
        if confirm:
            sale_order.action_confirm()
        return sale_order

    def _line(
        self,
        product,
        qty,
        price,
        proposed=None,
        native=None,
        origin=None,
        discount=0.0,
    ):
        """PoS order line as sent by the Point of Sale.

        :param proposed: sale order line proposed by this module
        :param native: sale order line linked by pos_sale (loaded lines)
        """
        subtotal = qty * price * (1 - discount / 100)
        values = {
            "discount": discount,
            "pack_lot_ids": [],
            "price_unit": price,
            "product_id": product.id,
            "price_subtotal": subtotal,
            "price_subtotal_incl": subtotal,
            "qty": qty,
            "tax_ids": [(6, 0, [])],
        }
        origin = origin or (native or proposed or self.env["sale.order.line"]).order_id
        if proposed:
            values["sale_settle_line_id"] = proposed.id
        if native:
            values["sale_order_line_id"] = {"id": native.id}
        if origin and (native or product == self.down_payment_product):
            values["sale_order_origin_id"] = {"id": origin.id, "name": origin.name}
        return values

    def _confirmation(
        self, sale_line, kind, ordered, before=0.0, ticket=0.0, price=0.0
    ):
        return {
            "sale_line_id": sale_line.id,
            "kind": kind,
            "ordered_qty": ordered,
            "charged_before_qty": before,
            "charged_ticket_qty": ticket,
            "price_unit": price,
        }

    def _pay_down_payment(self, sale_order, amount):
        self._create_pos_order(
            [self._line(self.down_payment_product, 1, amount, origin=sale_order)]
        )
        return sale_order.order_line.filtered("is_downpayment")

    def _create_pos_order(
        self,
        line_values,
        sale_order=None,
        mode="definitive",
        confirmations=None,
        partner=None,
        user=None,
        decision=None,
    ):
        """Create and pay a PoS order as the Point of Sale does."""
        if not self.main_pos_config.current_session_id:
            self.main_pos_config.open_ui()
        session = self.main_pos_config.current_session_id
        self.uid_sequence += 1
        uid = "00100-001-%04d" % self.uid_sequence
        total = sum(line["price_subtotal_incl"] for line in line_values)
        data = {
            "amount_paid": total,
            "amount_return": 0,
            "amount_tax": 0,
            "amount_total": total,
            "creation_date": fields.Datetime.to_string(fields.Datetime.now()),
            "fiscal_position_id": False,
            "to_invoice": False,
            "partner_id": (partner or self.partner).id,
            "pricelist_id": self.main_pos_config.pricelist_id.id,
            "lines": [(0, 0, values) for values in line_values],
            "name": "Order %s" % uid,
            "pos_session_id": session.id,
            "sequence_number": self.uid_sequence,
            "statement_ids": [
                (
                    0,
                    0,
                    {
                        "amount": total,
                        "name": fields.Datetime.now(),
                        "payment_method_id": self.main_pos_config.payment_method_ids[
                            0
                        ].id,
                    },
                )
            ],
            "uid": uid,
            "user_id": (user or self.env.user).id,
        }
        if sale_order:
            data["sale_settle"] = {
                "order_id": sale_order.id,
                "mode": mode,
                "confirmations": confirmations or [],
            }
            if decision:
                data["sale_settle"]["decision"] = decision
        PosOrder = self.env["pos.order"]
        if user:
            PosOrder = PosOrder.with_user(user)
        result = PosOrder.create_from_ui([{"data": data}])
        return self.env["pos.order"].browse(result[0]["id"])

    def _draft_order_values(self):
        if not self.main_pos_config.current_session_id:
            self.main_pos_config.open_ui()
        return {
            "session_id": self.main_pos_config.current_session_id.id,
            "partner_id": self.partner.id,
            "amount_tax": 0,
            "amount_total": 0,
            "amount_paid": 0,
            "amount_return": 0,
        }

    def _draft_settlement_order(self, sale_order=None, mode="definitive"):
        """Draft PoS order as left by the import, before being processed."""
        values = self._draft_order_values()
        if sale_order:
            values.update(
                {"sale_settle_sale_order_id": sale_order.id, "sale_settle_mode": mode}
            )
        return self.env["pos.order"].create(values)

    def _assert_settled(self, sale_order):
        self.assertEqual(sale_order.invoice_status, "invoiced")
        self.assertTrue(
            sale_order.currency_id.is_zero(sale_order.amount_unpaid),
            "Unpaid amount: %s" % sale_order.amount_unpaid,
        )
        self.assertTrue(
            all(picking.state == "cancel" for picking in sale_order.picking_ids)
        )
