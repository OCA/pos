**Point of Sale**

Go to *Point of Sale > Configuration > Settings*, select the point of sale
and, in the *Sales* section, enable *Update Sale Order With Charged
Quantities*. Then choose:

* *Allow Partial Pickup*: shows the *Partial Pickup* button, to settle only
  part of the sale order (disabled by default);
* *Ask What To Do With Differences*: before the payment, when the charged
  quantities, prices or discounts differ from the sale order, a window shows
  the differences and the cashier chooses between updating the sale order
  and selling everything in the Point of Sale while cancelling the sale order
  (disabled by default: then only the quantities are updated and the lines
  must keep the price and discount of the sale order);
* *Warn About Possible Double Charge*: warns the cashier when the order keeps
  the lines loaded from the sale order together with new lines for the same
  sale order lines (enabled by default).

To settle sale orders with down payments, set the *Down Payment Product* of
``pos_sale`` in the same section.

**Products, units and barcodes**

* Products sold by weight must be scanned with weight barcodes of the barcode
  nomenclature of the point of sale (rule *Weight Barcodes 3 Decimals*, pattern
  ``21.....{NNDDD}``, in the default nomenclature), or with price barcodes and
  the ``pos_price_to_weight`` module: with a plain price barcode the Point of
  Sale charges one unit, and such lines are not linked. The barcode of the
  product is the label barcode with the weight set to zeros and a valid check
  digit.
* The rounding of the units of measure of weighed products (*kg* rounds to
  0.01 by default) and the *Product Unit of Measure* decimal accuracy must be
  at least as precise as the weighing scale (usually 0.001 kg). Otherwise the
  quantity written on the sale order is rounded, its amount no longer matches
  the charged one and the settlement ends in an incident.
* Optionally, enable *Group Products in POS* on the unit of measure category
  (*Inventory > Configuration > UoM Categories*, developer mode): otherwise
  *Settle the order* loads, for instance, 10 kg as ten lines of 1 kg.

**Users**

* Cashiers settling sale orders need sales and inventory rights, as required
  by ``pos_sale`` itself.
* Only users with the extra right *Cancel Sale Orders When Settling* can sell
  everything in the Point of Sale and cancel the sale order. It is set in
  *Settings > Users & Companies > Users*, section *Extra Rights* (developer
  mode).
* Settlement incidents are listed and resolved by Point of Sale
  administrators.
