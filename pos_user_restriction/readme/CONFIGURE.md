With a POS Manager, open a point of sale configuration (`pos.config`) and
set the "Assigned users" field.

Then assign one of the restriction groups to users who should only access their
assigned points of sale:

- **"User: Assigned POS Only"** (under Point of Sale) for restricted POS users.
- **"POS Manager: Assigned POS Only"** (under Extra Rights) for branch managers
  who need POS Administrator permissions while remaining restricted to their
  assigned points of sale.

Allowed Employees: assign the same restricted user to "Authorized Employees"
to use employee credentials to log in to the PoS session and switch cashier.
