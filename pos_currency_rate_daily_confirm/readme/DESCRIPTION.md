When the point of sale opens, if a payment method takes a foreign currency and
the exchange rate of the day is still to decide (see *Currency Rate Daily
Confirmation*), a window asks the cashier for it. It suggests the published
rate and lets the cashier accept it, set their own or cancel. Cancelling keeps
the rate Odoo has.

The decided rate is the one the point of sale uses that day to take payments in
that currency and give change. Whoever operates the point of sale can decide it
while it is still to decide; a decided day is changed in the backend, by a user
who can change a decided exchange rate.

An own rate more than 25% away from the suggested one is refused, to catch a
mistyped rate.
