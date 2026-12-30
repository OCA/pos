This module extends the Point of Sale and lets you choose, for each point
of sale, if its orders are invoiced:

- 'No Invoice': orders cannot be invoiced from the payment screen;
- 'Optional': the cashier chooses, as in standard Odoo;
- 'Required': all orders are invoiced;

If the invoice option of an order does not match the setting, the pos ui
displays an error message and the order is not validated.

## 'No Invoice' Option

- The invoice option stays off when a company is selected as customer;
- An order with the invoice option on cannot be validated;
- The refund of an invoiced order is still invoiced, because the invoice
  needs its credit note;

## 'Required' Option

- New orders have the invoice option on and it cannot be switched off;
- As for any invoiced order, a customer is needed to validate the order;
- Refunds are always invoiced, including those of orders that were not;
- An order opened before the setting was changed asks to switch the
  invoice option on before it is validated;
