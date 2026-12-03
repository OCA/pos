This trivial module improves the Point of Sale odoo module.

By default, in odoo, if cashier create a new order, the default category will
be the current (previously selected) category. For many cashiers, it is more
logic to reset to 'Start Category' (or root category, if not start category is defined).
This module change this behaviour, reseting the selected category to the default one at
each new order.
