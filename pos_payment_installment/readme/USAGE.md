On the payment screen, pick a payment method that has a plan. A window lists the
options for the amount of the new payment line: the single payment and each
option of the plan whose installment is not below the minimum of the plan. The
cashier picks one and can type the NSU, the authorization code and the brand of
the card receipt. Without a plan, nothing changes.

![Installments window of the Point of Sale](../static/description/installment_popup.png)

**Interest charged by the card issuer.** The payment keeps its amount and the
order is not changed. The number of installments, the plan and the interest are
registered on the payment, with the card data (in the standard fields of the
Point of Sale payment: *Payment reference number*, *Payment APPR Code* and
*Brand of card*).

**Interest charged by the store.** The interest is calculated only on the part
of the order paid in installments with that option. The order gets a line with
the surcharge product for the interest, the total grows by exactly that amount,
and the payment line covers the base plus the interest. When the cashier changes
the amount of the payment line, the interest follows; when the line is removed,
the surcharge line goes away. With several payment lines, one surcharge line
sums the interest of all of them.

![Order with the surcharge line of the store interest](../static/description/order_surcharge_line.png)

![Payment screen with the payment line that includes the interest](../static/description/payment_screen_interest.png)

The rules of the options are written in Python (`_get_options` of the plan) and
ported to JavaScript for the Point of Sale. The tests of both sides pin the same
values, so a rule changed on one side only fails the tests of the other.

When the payment method splits the transactions, closing the session creates an
accounting payment for each Point of Sale payment, and it receives the
installments, the interest and the card data (brand, NSU and authorization code
of the *Account Payment Installments* module).

**Editing the amount.** The interest follows every key typed on the numpad,
whoever charges it. Erasing the amount keeps the option for the next digits. When
the plan no longer offers the option for the amount (below the minimum
installment, for instance), the line goes back to a single payment and the
surcharge line leaves the order. Nothing opens while the cashier types: the line
shows the notice *Installments reset: below the minimum*. When the cashier
validates the order, the window of the options opens for each marked line that
has options for its amount now (the option chosen before is selected if it is
offered again). Choosing an option goes on with the validation using the new
value; discarding the window stops it. A marked line with no option for its
amount stays a single payment, without asking.

![Notice of the line whose installments were reset](../static/description/installments_reset_notice.png)

**Orders that do not match the plan.** An order made at the counter is a sale
that already happened. When it reaches the server with installments that the
plan does not offer as it is now (the plan was changed after the sale, the Point
of Sale was offline, a plan that is not the one of the payment method, installments
without a plan), it is accepted as it was made and a note on the order tells the
difference. Editing such a payment in the backend is refused.
