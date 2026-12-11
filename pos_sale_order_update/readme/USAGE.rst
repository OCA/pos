**Settle a sale order**

#. In the Point of Sale, click *Quotation/Order*, select the sale order and
   choose *Settle the order*. The customer of the sale order is set and cannot
   be changed in this order; to settle another sale order, use a new order.
#. Remove the loaded lines, keep the down payment deduction if any, and scan
   the labels of the packages delivered. Each product of the sale order is
   proposed for its sale order line, with its price and discount; if the
   product has several lines, choose one.
#. Other products can be added to the same order: they are sold as standard
   Point of Sale lines and are not added to the sale order.
#. If the customer only takes part of the order and partial pickups are
   allowed, click *Partial Pickup* (click it again to go back to a definitive
   settlement). A partial pickup cannot deduct down payments: the deduction is
   removed while the order is a partial pickup and restored afterwards.
#. Click *Payment*. A definitive settlement is not possible while a product of
   the sale order is not linked to it (for instance, a price label), and a
   partial pickup cannot deduct down payments. Without *Ask What To Do With
   Differences*:

   * confirm the cancellation of the sale order lines not charged in a
     definitive settlement, or the quantities above the ordered ones in a
     partial pickup;
   * the payment is blocked while a line linked to the sale order has another
     price or discount.
#. Pay the order.

**Differences with the sale order**

With *Ask What To Do With Differences*, clicking *Payment* opens a single
window when the charged quantities, prices or discounts differ from the sale
order. It shows, per product, what was ordered and what is charged; prices
above the agreed ones are highlighted. The cashier chooses:

* *Update the sale order*. For every sale order line, its lines in the order
  are grouped by price and discount:

  * the group with the agreed price and discount, otherwise the one with the
    largest quantity, settles the sale order line: their quantities are added
    and the sale order line takes their price and discount;
  * the other groups stay as standard Point of Sale lines;
  * in a partial pickup, or when part of the sale order line was already
    picked up, what is charged with other price or discount goes to a new line
    of the sale order, and the original line keeps the agreed terms for the
    rest;
  * the lines not charged are cancelled in a definitive settlement;
  * a price above the agreed one requires checking *The customer accepts the
    prices above the agreed ones*; the acceptance is recorded with the
    settlement.

* *Sell in the Point of Sale and cancel the sale order*, only for users with
  the extra right *Cancel Sale Orders When Settling*, and only when nothing of
  the sale order was picked up before. Everything is sold as standard Point of
  Sale lines, the sale order and its delivery are cancelled, and the down
  payment deduction stays in the order without link, so that the customer
  does not lose the down payment.
* *Back*, to correct the order.

Example: a sale order of 10 kg at 10.00 settled with packages of 5 kg and 4 kg
at 10.00 and 3 kg with a 10% discount ends with 9 kg at 10.00; the 3 kg are
a sale of the Point of Sale.

**Result and incidents**

* The *Sale Settlement* tab of the Point of Sale order shows the settled sale
  order, the mode, the decision, the state, the details and the
  confirmations. The sale order gets a note in its chatter.
* The decision of the cashier is kept with the settlement, and the cancelled
  lines, the quantities above the ordered ones and the accepted prices as its
  confirmations.
* Settlements that could not be applied are listed in *Point of Sale > Orders
  > Settlement Incidents*, with the reason. The order was paid as a standard
  Point of Sale order and the sale order was not updated. Solve them with the
  standard tools (sale order quantities, prices, deliveries) and click *Mark
  Settlement As Resolved*: they are never applied again automatically.
