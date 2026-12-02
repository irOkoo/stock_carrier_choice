{
    "name": "Stock Carrier Choice on Validation",
    "summary": "Ask for the carrier when validating an outgoing transfer without one",
    "version": "19.0.1.0.0",
    "category": "Inventory/Delivery",
    "author": "IROKOO",
    "website": "https://github.com/irokoo/stock_carrier_choice",
    "license": "LGPL-3",
    "depends": ["stock_delivery"],
    "data": [
        "security/ir.model.access.csv",
        "views/stock_picking_type_views.xml",
        "wizard/stock_carrier_choice_views.xml",
    ],
    "assets": {
        "web.assets_tests": [
            "stock_carrier_choice/static/tests/tours/*.js",
        ],
    },
    "installable": True,
}
