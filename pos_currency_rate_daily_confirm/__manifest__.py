# Copyright 2026 La Casa del Carpintero
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

{
    "name": "Point of Sale: Currency Rate Daily Confirmation",
    "summary": "The cashier decides the exchange rate of the day when the point "
    "of sale opens: the published one or their own",
    "version": "20.0.1.0.0",
    "category": "Sales/Point of Sale",
    "website": "https://github.com/OCA/pos",
    "author": "La Casa del Carpintero, Odoo Community Association (OCA)",
    "license": "AGPL-3",
    "depends": ["point_of_sale", "currency_rate_daily_confirm"],
    "assets": {
        "point_of_sale._assets_pos": [
            "pos_currency_rate_daily_confirm/static/src/app/**/*",
        ],
    },
}
