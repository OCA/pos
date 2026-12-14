* One sale order per settlement order.
* Products that were not in the sale order are sold as standard Point of Sale
  lines; they are not added to the sale order.
* Taxes must be those of the sale order line: a different fiscal position in
  the Point of Sale ends in an incident.
* The acceptance of a price above the agreed one is declared by the cashier;
  the module records it but cannot verify it.
* The module prevents a settlement from being applied twice, not a double
  charge between cash registers or offline ones.
* Sale orders with invoices issued from Sales, or with validated transfers,
  are not settled automatically, nor cancelled.
* Down payments larger than the final amount, or refunds of settlement
  orders, must be handled with the standard tools.
* Concurrency must also be checked on a staging database: the unit tests run
  in a single transaction.
* Loyalty rewards of goods may require a bridge module with
  ``pos_sale_loyalty`` (extension hook ``_pos_settle_get_syncable_lines``).
