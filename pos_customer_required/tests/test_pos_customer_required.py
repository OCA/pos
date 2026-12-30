from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestPosCustomerRequired(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pos_config = cls.env["pos.config"].create({"name": "Customer Required"})

    def _create_order(self, require_customer, **vals):
        self.pos_config.require_customer = require_customer
        session = self.env["pos.session"].create(
            {"user_id": self.env.uid, "config_id": self.pos_config.id}
        )
        return self.env["pos.order"].create(
            {
                "session_id": session.id,
                "partner_id": False,
                "amount_tax": 0.0,
                "amount_total": 0.0,
                "amount_paid": 0.0,
                "amount_return": 0.0,
                **vals,
            }
        )

    def test_customer_not_required(self):
        order = self._create_order("no", state="paid")
        self.assertFalse(order.partner_id)

    def test_draft_order_without_customer_is_accepted(self):
        order = self._create_order("order")
        self.assertEqual(order.state, "draft")

    def test_cancelled_order_without_customer_is_accepted(self):
        order = self._create_order("order")
        order.state = "cancel"
        self.assertFalse(order.partner_id)

    def test_paid_order_without_customer_is_refused(self):
        for require_customer in ("payment", "order"):
            with (
                self.subTest(require_customer=require_customer),
                self.assertRaisesRegex(ValidationError, "Customer is required"),
                self.cr.savepoint(),
            ):
                self._create_order(require_customer, state="paid")

    def test_draft_order_without_customer_cannot_become_paid(self):
        order = self._create_order("payment")
        with self.assertRaisesRegex(ValidationError, "Customer is required"):
            order.state = "paid"

    def test_backend_payment_without_customer_is_refused(self):
        order = self._create_order("payment")
        wizard = (
            self.env["pos.make.payment"].with_context(active_id=order.id).create({})
        )
        with self.assertRaisesRegex(UserError, "anonymous order"):
            wizard.check()

    def test_setting_is_locked_while_a_session_is_open(self):
        """Closing the session would fail on its orders without customer"""
        self._create_order("no", state="paid")
        with self.assertRaisesRegex(UserError, "Require Customer"):
            self.pos_config.require_customer = "payment"

    def test_setting_is_saved_from_the_settings_screen(self):
        self.env["res.config.settings"].create(
            {"pos_config_id": self.pos_config.id, "pos_require_customer": "order"}
        )
        self.assertEqual(self.pos_config.require_customer, "order")
