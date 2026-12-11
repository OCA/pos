This module keeps the sale orders settled in the Point of Sale in line with
what was actually charged and delivered, typically products weighed on a
scale when the customer picks up the order (butcher's, delicatessen, bakery).

In the standard ``pos_sale`` module, only the lines loaded with *Settle the
order* are linked to the sale order. Products added afterwards (weight, price
or GS1 barcodes, or clicks) are plain Point of Sale lines, and the sale order
never takes the charged quantity: it stays *To Invoice*, keeps an unpaid
amount and its delivery keeps the stock reserved. Besides, units of measure
that are not grouped in the Point of Sale are loaded as lines of one unit.

With this module, a settlement becomes an explicit operation:

* the order remembers the sale order it settles, even if the cashier removes
  the loaded lines or reloads the Point of Sale, and its customer cannot be
  changed;
* every product of the sale order added to the order receives a *proposed*
  link to its sale order line, as a separate line, never merged, with the
  price and discount of the sale order line; when the product has several
  lines in the sale order, the cashier chooses one;
* the settlement is *definitive* (the sale order takes the charged
  quantities, and the lines not charged are cancelled after a confirmation)
  or, if allowed, a *partial pickup* (the sale order is never reduced and the
  rest stays pending for another pickup);
* before the payment, the Point of Sale checks the coverage of the sale order
  and asks for the confirmations needed;
* once the order is paid, the server coordinates the sale order, validates
  the settlement again (identity, product, taxes, prices, coverage,
  confirmations, down payments and amounts) and, only then, turns the
  proposals into standard links and sets the quantities of the sale order.
  ``pos_sale`` then updates the delivery, the invoice status and the unpaid
  amount;
* optionally, the cashier chooses what to do when the charged quantities,
  prices or discounts differ from the sale order: update the sale order,
  prices and discounts included, or sell everything in the Point of Sale and
  cancel the sale order. A price above the agreed one requires the acceptance
  of the customer;
* when the settlement cannot be applied, the order is kept as a standard Point
  of Sale order and a *settlement incident* is recorded for a manual
  resolution. Incompatible links to other sale orders are detached.

The sale order gets a note in its chatter when a settlement is applied or
rejected for commercial reasons (never for a settlement that does not belong
to it), and the Point of Sale order keeps the details in its *Sale Settlement*
tab.
