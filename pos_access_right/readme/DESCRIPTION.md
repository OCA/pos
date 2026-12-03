This module restricts which actions cashiers can perform in the Point of
Sale. A user who does not belong to a group cannot perform the corresponding
action. It adds the following groups to Odoo:

- **PoS - Negative Quantity**: The cashier can sell negative quantity in
  Point Of Sale (ie, can return products);
- **PoS - Discount**: The cashier can set Discount in Point Of Sale;
- **PoS - Change Unit Price**: The cashier can change the unit price of
  a product in Point Of Sale;
- **PoS - Many Orders**: The cashier can handle many orders at the same time;
- **PoS - Delete Order**: The cashier can delete a full order;
- **PoS - Delete Order Line**: The cashier can delete a line in an order;
- **PoS - Payment**: The cashier can charge orders in Point Of Sale;
