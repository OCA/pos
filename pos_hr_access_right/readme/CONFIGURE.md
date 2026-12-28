Once installed, you must assign the appropriate access rights to the
users linked to the respective employees. Employees who are not linked
to a user will inherit the permissions of the currently logged-in user.

When the Point of Sale identifies cashiers as employees (`module_pos_hr`),
deleting a whole order requires the Delete Order right on both the cashier
(employee) and the user who opened the session, as in 16.0.

Deleting an order line follows the same rule: with `module_pos_hr` it
requires the Delete Order Line right on the active cashier (employee) and
on the user who opened the session.
