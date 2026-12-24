This module adds the first name and last name fields of the
`partner_firstname` module to the customer form of the point of sale, so
that they can be viewed and edited from there.

Odoo computes whether a customer is a company, by default from its Tax ID.
A company without a Tax ID is therefore handled as an individual, and its
name has to be entered in the last name field.
