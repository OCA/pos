1. Create an installment plan (menu *Card Installment Plans*, in the *Payments* menu
   of Accounting) and set its *PoS Payment Methods*: the methods whose payments are offered the plan.
   Use the methods of a card terminal that is not connected to Odoo. The
   currency of the plan must be the currency of the Point of Sale.
2. In each option of the plan, set who pays the interest and, for the customer,
   who charges it: *Provider* (the card issuer, nothing changes in the order) or
   *Company* (the store, the order grows).
3. For interest charged by the store, check the *Installment Surcharge Product*
   in the Point of Sale settings (next to the tip product). *Account Payment Installments* ships one,
   without taxes. Its income account receives the interest. The installation
   fills it on the existing configurations. Leave it empty to charge no
   interest at the Point of Sale: the options charged by the store are then not
   offered, in the Point of Sale and on the server.
4. Give the cashiers the rights they already have: the plans are loaded with the
   rest of the Point of Sale data.

![Installment plan with PoS payment methods](../static/description/installment_plan_pos_methods.png)
