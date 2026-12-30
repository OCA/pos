{
    "name": "POS - Blind Session Closing HR",
    "version": "18.0.1.0.0",
    "summary": "Keep POS closing amounts hidden when pos_hr is installed",
    "category": "Point of Sale",
    "author": "Binhex, Odoo Community Association (OCA)",
    "website": "https://github.com/OCA/pos",
    "license": "AGPL-3",
    "depends": ["pos_blind_session_closing", "pos_hr"],
    "assets": {
        "point_of_sale._assets_pos": [
            (
                "after",
                "pos_hr/static/src/overrides/components/closing_popup/"
                "closing_popup.xml",
                "pos_blind_session_closing_hr/static/src/xml/closing_popup.xml",
            ),
        ],
        "web.assets_tests": [
            "pos_blind_session_closing_hr/static/tests/tours/"
            "pos_blind_session_closing_hr_tour.esm.js",
        ],
    },
    "auto_install": True,
    "installable": True,
}
