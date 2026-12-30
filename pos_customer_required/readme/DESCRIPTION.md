This module was written to extend the functionality of odoo pos and
allows you to require a customer for each pos order. In the pos session
configuration, you can choose to require the customer for pos orders.

If a customer is not selected, the pos ui will display an error message.
In the backend the customer field is required when needed: draft and
cancelled orders are accepted without customer, paid orders are not.

Two new options are available:

- Customer 'Required before starting the order';
- Customer 'Required before paying';

## 'Required before starting the order' Option

In the frontend PoS, adding a product to an order without customer opens
the customer list first.

- Once a customer is selected, the product is added to the order;
- If the list is closed without selecting a customer, nothing is added;
- Users can not 'deselect a customer', only select an other one;

## 'Required before paying' Option

In the frontend PoS, the user can start selling, but if the user tries
to make payment and if a customer is not selected, the pos ui will
display an error message.

![image](../static/description/frontend_pos_error_message.png)
