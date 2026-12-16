- Receivables per installment: when the session is closed with the aggregated
  entry of the payment method, the installments and the card data stay on the
  Point of Sale payment and are not carried to a receivable per installment.
  Only the accounting payments of the methods that split the transactions get
  them.
- Terminal integrated with Odoo (TEF): the `use_payment_terminal` methods are not
  offered a plan. The place for a future integration is the
  `_ocaPaymentTerminalGetData` hook of `pos_payment_terminal` (OCA/pos), which
  would fill the installments and the card data from the terminal.
- Fiscal receipts (for example the Brazilian NFC-e): this module does not send
  the card data and the installments to the fiscal document. A localization
  module is expected to do it.
- Changing the installments of a payment line that already exists: the cashier
  removes the line and picks the method again.
- The installments and the NSU are not printed on the receipt beyond the
  installments next to the name of the payment method.
- Plans in another currency than the one of the Point of Sale are not offered.
