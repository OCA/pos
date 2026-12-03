After installing the module, no user belongs to the seven groups. Assign
them to the cashiers according to the actions each one must be allowed to
perform.

A cashier outside the `PoS - Payment` group cannot charge orders.

When demo data is installed, the Point of Sale `User` group
(`point_of_sale.group_pos_user`) implies the seven groups, so every POS user
has them by default. Remove that implication, or use a database without demo
data, to test the restrictions.
